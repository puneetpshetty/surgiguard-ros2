from setuptools import setup
setup(name='surgiguard_bridge',version='0.1.0',packages=['surgiguard_bridge'],data_files=[('share/ament_index/resource_index/packages',['resource/surgiguard_bridge']),('share/surgiguard_bridge',['package.xml'])],entry_points={'console_scripts':['replay=surgiguard_bridge.replay:main']})
