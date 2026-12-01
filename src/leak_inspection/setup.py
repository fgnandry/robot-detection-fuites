from glob import glob

from setuptools import find_packages, setup

package_name = 'leak_inspection'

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
    description='Pilotage de la tourelle et interface avec la caméra acoustique.',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'inspection_node = leak_inspection.inspection_node:main',
        ],
    },
)
