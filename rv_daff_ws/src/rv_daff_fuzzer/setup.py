from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'rv_daff_fuzzer'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='pes2ug23cs442',
    maintainer_email='pes2ug23cs442@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'fuzzer_node = rv_daff_fuzzer.fuzzer_node:main',
            'fuzzer_enhanced = rv_daff_fuzzer.fuzzer_enhanced:main',
        ],
    },
)
