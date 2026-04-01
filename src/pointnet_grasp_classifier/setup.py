from setuptools import find_packages, setup

package_name = 'pointnet_grasp_classifier'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='qingque_love_fuxuan',
    maintainer_email='qingque_love_fuxuan@todo.todo',
    description='PointNet++ Gazebo point cloud classifier',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'gazebo_classifier = pointnet_grasp_classifier.scripts.gazebo_classifier:main',
            'cloud_simulator = pointnet_grasp_classifier.scripts.cloud_simulator:main',
        ],
    },
)
