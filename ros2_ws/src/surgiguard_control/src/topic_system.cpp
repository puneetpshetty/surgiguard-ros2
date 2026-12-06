// Non-real-time topic transport for synthetic simulation ONLY.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <limits>
#include <memory>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>
#include "hardware_interface/system_interface.hpp"
#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "pluginlib/class_list_macros.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_lifecycle/state.hpp"
#include "sensor_msgs/msg/joint_state.hpp"

namespace surgiguard_control {
using hardware_interface::CallbackReturn;
using hardware_interface::return_type;
class TopicSystem : public hardware_interface::SystemInterface {
public:
  CallbackReturn on_init(const hardware_interface::HardwareInfo & info) override {
    if (SystemInterface::on_init(info) != CallbackReturn::SUCCESS) return CallbackReturn::ERROR;
    if (info_.joints.size()!=16) return CallbackReturn::ERROR;
    for (const auto & j : info_.joints) {
      if (j.command_interfaces.size()!=1 || j.command_interfaces[0].name!="position" ||
          j.state_interfaces.size()!=2) return CallbackReturn::ERROR;
      names_.push_back(j.name);
      try {
        low_.push_back(std::stod(j.command_interfaces[0].min));
        high_.push_back(std::stod(j.command_interfaces[0].max));
      } catch (...) { return CallbackReturn::ERROR; }
    }
    pos_.resize(16,0.); vel_.resize(16,0.); cmd_.resize(16,0.);
    return CallbackReturn::SUCCESS;
  }
  std::vector<hardware_interface::StateInterface> export_state_interfaces() override {
    std::vector<hardware_interface::StateInterface> out;
    for (size_t i=0;i<names_.size();++i) {
      out.emplace_back(names_[i],hardware_interface::HW_IF_POSITION,&pos_[i]);
      out.emplace_back(names_[i],hardware_interface::HW_IF_VELOCITY,&vel_[i]);
    }
    return out;
  }
  std::vector<hardware_interface::CommandInterface> export_command_interfaces() override {
    std::vector<hardware_interface::CommandInterface> out;
    for (size_t i=0;i<names_.size();++i)
      out.emplace_back(names_[i],hardware_interface::HW_IF_POSITION,&cmd_[i]);
    return out;
  }
  CallbackReturn on_configure(const rclcpp_lifecycle::State &) override {
    node_=std::make_shared<rclcpp::Node>("surgiguard_topic_transport");
    executor_=std::make_unique<rclcpp::executors::SingleThreadedExecutor>();
    executor_->add_node(node_);
    pub_=node_->create_publisher<sensor_msgs::msg::JointState>("/surgiguard/joint_command",10);
    sub_=node_->create_subscription<sensor_msgs::msg::JointState>(
      "/surgiguard/sim_joint_states",rclcpp::SensorDataQoS(),
      [this](sensor_msgs::msg::JointState::ConstSharedPtr msg) { receive(*msg); });
    received_=false;
    return CallbackReturn::SUCCESS;
  }
  CallbackReturn on_activate(const rclcpp_lifecycle::State &) override {
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
    while (rclcpp::ok() && std::chrono::steady_clock::now()<deadline) {
      executor_->spin_some();
      if (fresh()) { std::copy(pos_.begin(),pos_.end(),cmd_.begin()); return CallbackReturn::SUCCESS; }
      std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    return CallbackReturn::ERROR;
  }
  CallbackReturn on_deactivate(const rclcpp_lifecycle::State &) override {
    if (fresh()) { std::copy(pos_.begin(),pos_.end(),cmd_.begin()); publish(); }
    return CallbackReturn::SUCCESS;
  }
  return_type read(const rclcpp::Time &,const rclcpp::Duration &) override {
    if (!executor_) return return_type::ERROR;
    executor_->spin_some();
    return fresh()?return_type::OK:return_type::ERROR;
  }
  return_type write(const rclcpp::Time &,const rclcpp::Duration &) override {
    if (!fresh() || !std::all_of(cmd_.begin(),cmd_.end(),[](double v){return std::isfinite(v);}))
      return return_type::ERROR;
    publish();return return_type::OK;
  }
private:
  bool fresh() const {
    return received_ && std::chrono::steady_clock::now()-last_<std::chrono::seconds(1);
  }
  void receive(const sensor_msgs::msg::JointState &msg) {
    if (msg.name.size()!=16 || msg.position.size()!=16 || msg.velocity.size()!=16) return;
    const int64_t stamp=static_cast<int64_t>(msg.header.stamp.sec)*1000000000LL+msg.header.stamp.nanosec;
    if (received_ && stamp<=stamp_) return;
    std::unordered_map<std::string,size_t> map;
    for (size_t i=0;i<16;++i) if (!map.emplace(msg.name[i],i).second) return;
    std::vector<double> p(16),v(16);
    for (size_t i=0;i<16;++i) {
      const auto it=map.find(names_[i]);if (it==map.end()) return;
      p[i]=msg.position[it->second];v[i]=msg.velocity[it->second];
      if (!std::isfinite(p[i]) || !std::isfinite(v[i])) return;
    }
    std::copy(p.begin(),p.end(),pos_.begin());std::copy(v.begin(),v.end(),vel_.begin());
    stamp_=stamp;last_=std::chrono::steady_clock::now();received_=true;
  }
  void publish() {
    sensor_msgs::msg::JointState msg;msg.name=names_;
    for (size_t i=0;i<16;++i) msg.position.push_back(std::clamp(cmd_[i],low_[i],high_[i]));
    pub_->publish(msg);
  }
  std::vector<std::string> names_;
  std::vector<double> pos_,vel_,cmd_,low_,high_;
  rclcpp::Node::SharedPtr node_;
  std::unique_ptr<rclcpp::executors::SingleThreadedExecutor> executor_;
  rclcpp::Publisher<sensor_msgs::msg::JointState>::SharedPtr pub_;
  rclcpp::Subscription<sensor_msgs::msg::JointState>::SharedPtr sub_;
  std::chrono::steady_clock::time_point last_{};
  bool received_{false};
  int64_t stamp_{0};
};
}
PLUGINLIB_EXPORT_CLASS(surgiguard_control::TopicSystem,hardware_interface::SystemInterface)
