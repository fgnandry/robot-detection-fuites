from glob import glob

from setuptools import find_packages, setup

package_name = 'leak_reporting'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*')),
        ('share/' + package_name + '/launch', glob('launch/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='fgnandry',
    description='Base de données des fuites, calcul du coût et rapport HTML.',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'reporting_node = leak_reporting.reporting_node:main',
        ],
    },
)
