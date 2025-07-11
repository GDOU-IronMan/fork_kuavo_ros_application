# !/bin/bash


kuavo_ros_application_dir=$(realpath "$(dirname "$(dirname "$(dirname "$0")")")")
echo "kuavo_ros_application_dir: $kuavo_ros_application_dir"
abs_script_dir=$(realpath "$(dirname "$0")")

echo "Building the project in $kuavo_ros_application_dir"

# Build Livox-SDK
if [ ! -f "/usr/local/lib/liblivox_sdk_static.a" ] ; then
    echo "Building Livox-SDK..."
    cd $abs_script_dir/Livox-SDK
    mkdir -p build
    cd build
    rm -rf * || true
    cmake .. && make -j$(nproc)
    sudo make install
else
    echo "Livox-SDK already installed, skipping..."
fi

# Build Livox-SDK2
if [ ! -f "/usr/local/lib/liblivox_lidar_sdk_static.a" ] && [ ! -f "/usr/local/lib/liblivox_lidar_sdk_shared.so" ]; then
    echo "Building Livox-SDK2..."
    cd $abs_script_dir/Livox-SDK2
    mkdir -p build
    cd build
    rm -rf * || true
    cmake .. && make -j$(nproc)
    sudo make install
else
    echo "Livox-SDK2 already installed, skipping..."
fi

# install ros dependencies
cd $kuavo_ros_application_dir
sudo apt-key adv --keyserver keyserver.ubuntu.com --recv-keys F42ED6FBAB17C654
rosdep update --rosdistro noetic
rosdep install --from-paths src --ignore-src -r -y

# Build livox_ros_driver2
cd $kuavo_ros_application_dir
catkin build -DROS_EDITION=ROS1 livox_ros_driver2

# Build fast_lio and livox_fast_lio
cd $abs_script_dir/src/FAST_LIO
git submodule update --init
cd $kuavo_ros_application_dir
catkin build fast_lio

# Build octomap_mapping
cd $kuavo_ros_application_dir
sudo apt-get install -y octovis
catkin build octomap_mapping octomap_rviz_plugins

# Build pointcloud_to_laserscan
sudo apt-get install -y ros-noetic-tf2-sensor-msgs
cd $kuavo_ros_application_dir
catkin build pointcloud_to_laserscan

# Build kuavo_mapping
cd $kuavo_ros_application_dir
catkin build kuavo_mapping

# Build foxglove_bridge
cd $kuavo_ros_application_dir
cp -r $abs_script_dir/src/ros-foxglove-bridge/tls/* ~/.tls
sudo apt-get install -y ros-noetic-ros-babel-fish
catkin build foxglove_bridge

cd $kuavo_ros_application_dir
sudo apt-get install -y python3-pip
pip3 install open3d==0.13.0
catkin build navigation kuavo_navigation mpc_local_planner teb_local_planner

mkdir -p ~/maps || echo "~/maps already exists"

pip install -U numpy
