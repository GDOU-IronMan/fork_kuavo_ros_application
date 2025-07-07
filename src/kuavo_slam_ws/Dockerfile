FROM osrf/ros:noetic-desktop-full
FROM nvidia/opengl:1.2-glvnd-runtime-ubuntu20.04

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Shanghai

# GPU support
ENV NVIDIA_VISIBLE_DEVICES all
ENV NVIDIA_DRIVER_CAPABILITIES graphics,utility,compute
###################  first system wide configuration ###################################
# change timezone (this is very important otherwise many ROS topic time will be strange)
# TODO: please modify it to your timezone accordingly
# ENV TZ=Asia/Shanghai
# ENV TZ=America/New_York
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

RUN apt-get update -y && apt-get install ca-certificates -y && \
    sh -c 'echo "deb https://mirrors.ustc.edu.cn/ubuntu/ focal main restricted universe multiverse\ndeb https://mirrors.ustc.edu.cn/ubuntu/ focal-updates main restricted universe multiverse\ndeb https://mirrors.ustc.edu.cn/ubuntu/ focal-backports main restricted universe multiverse\ndeb https://mirrors.ustc.edu.cn/ubuntu/ focal-security main restricted universe multiverse" > /etc/apt/sources.list' && \
    apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get install -y tzdata && \
    apt-get install -y dirmngr gnupg2 && \
    sh -c 'echo "deb http://mirrors.ustc.edu.cn/ros/ubuntu/ focal main" > /etc/apt/sources.list.d/ros-latest.list' && \
    apt-key adv --keyserver 'hkp://keyserver.ubuntu.com:80' --recv-key C1CF6E31E6BADE8868B172B4F42ED6FBAB17C654 &&\
    rm -rf /var/lib/apt/lists/*

# >>> Tools <<<
ENV ZSH_CUSTOM=/root/.oh-my-zsh/custom
# zsh
RUN apt-get update -y \
    && apt-get install -y git wget \
    && git clone https://github.com/ohmyzsh/ohmyzsh.git /root/.oh-my-zsh \
    && git clone https://github.com/zsh-users/zsh-autosuggestions.git $ZSH_CUSTOM/plugins/zsh-autosuggestions \
    && git clone https://github.com/zsh-users/zsh-syntax-highlighting.git $ZSH_CUSTOM/plugins/zsh-syntax-highlighting \
    && sh -c "$(wget -O- https://github.com/deluan/zsh-in-docker/releases/download/v1.1.5/zsh-in-docker.sh)" -- \
    -t ys \
    -p git \
    -p zsh-syntax-highlighting \
    -p zsh-autosuggestions

# Gnome terminal support
RUN apt-get update -y \
    && apt-get install -y gnome-terminal \
    dbus-x11 \
    libcanberra-gtk-module \ 
    libcanberra-gtk3-module

# ros
RUN apt-get update -y \
    && apt-get install -y wget python3 python3-yaml python3-distro\
    && apt-get install -y ros-noetic-ros-base python3-rosdep python3-rosinstall \
    python3-rosinstall-generator python3-wstool python3-catkin-tools build-essential \
    && apt-get install ros-noetic-plotjuggler* -y \
    && apt-get install -y ros-noetic-eigen-conversions \
    && apt-get install -y ros-noetic-roslint \
    && apt-get install -y ros-noetic-costmap-converter \
    && apt-get install -y ros-noetic-move-base-msgs \
    && apt-get install -y ros-noetic-mbf-costmap-core \
    && apt-get install -y ros-noetic-mbf-msgs \
    && apt-get install -y ros-noetic-teb-local-planner \
    && apt-get install -y ros-noetic-interactive-markers ros-noetic-tf ros-noetic-tf2-ros ros-noetic-urdf \
    ros-noetic-kdl-parser ros-noetic-robot-state-publisher  ros-noetic-rqt-graph \
    && apt-get install -y ros-noetic-realtime-tools ros-noetic-ros-control ros-noetic-xacro\
    && echo 'source /opt/ros/noetic/setup.bash' >> /root/.bashrc \
    && echo 'source /opt/ros/noetic/setup.zsh' >> /root/.zshrc \
    && echo "chooses:" > fish_install.yaml \
    && echo "- {choose: 3, desc:''}" >> fish_install.yaml 

# 注释掉 . ~/.zshrc 2>/dev/null    
RUN wget http://fishros.com/install -O fishros \ 
    && sed -i '/\. ~\/\.zshrc 2>\/dev\/null/s/^/#/' fishros \
    && /bin/bash fishros

RUN rm -rf fish_install.yaml \
    && rm -rf /var/lib/apt/lists/*  /tmp/* /var/tmp/* \
    && apt clean && apt autoclean 

##### kuavo
RUN apt-get update -y && apt-get install libeigen3-dev libboost-all-dev -y \
    && apt-get install libyaml-cpp-dev libtinyxml2-dev -y \
    && apt-get install libncurses5-dev libncursesw5-dev -y \
    && apt-get install libmodbus-dev -y \
    && apt-get install libprotobuf-c-dev  -y \ 
    && apt-get install -y libbullet-dev \
    && apt-get install -y libsdl1.2-dev \
    && apt-get install -y libsdl-image1.2-dev \
    && apt-get install libwebsocketpp-dev -y \
    && apt-get install nlohmann-json3-dev -y \
    && apt-get install libasio-dev -y \
    && apt-get install liblcm-dev libgflags-dev libgoogle-glog-dev liblmdb-dev -y \
    && apt-get install libgflags-dev libgoogle-glog-dev liblmdb-dev -y 
    
# lcm lib
RUN apt-get update -y && apt-get install build-essential libglib2.0-dev git cmake -y \
    && git clone https://github.com/lcm-proj/lcm.git \
    && sed -i '/find_package(GLib2 REQUIRED)/a find_package(Python3 3.8 REQUIRED COMPONENTS Interpreter Development)' lcm/CMakeLists.txt \
    && cd lcm \
    && mkdir build && cd build  \
    && cmake .. \
    && make -j$(nproc) \
    && make install
RUN ln -sf /usr/lib/x86_64-linux-gnu/liblcm.so  /usr/local/lib/liblcm.so
# drake
RUN apt-get update -y && apt-get install --no-install-recommends ca-certificates gnupg lsb-release wget -y \
    && wget -qO- https://drake-apt.csail.mit.edu/drake.asc | gpg --dearmor - | tee /etc/apt/trusted.gpg.d/drake.gpg >/dev/null \
    && echo "deb [arch=amd64] https://drake-apt.csail.mit.edu/$(lsb_release -cs) $(lsb_release -cs) main" | tee /etc/apt/sources.list.d/drake.list >/dev/null \
    && apt-get update -y \
    && apt-get install --no-install-recommends drake-dev=1.19.0-1 -y \
    && echo 'export PATH="/opt/drake/bin${PATH:+:${PATH}}"' >> /root/.zshrc \
    && echo "export PYTHONPATH=\"/opt/drake/lib/python\$(python3 -c 'import sys; print(\"{0}.{1}\".format(*sys.version_info))')/site-packages\${PYTHONPATH:+:\${PYTHONPATH}}\"" >> /root/.zshrc \
    && echo 'export PATH="/opt/drake/bin${PATH:+:${PATH}}"' >> /root/.bashrc \
    && echo "export PYTHONPATH=\"/opt/drake/lib/python\$(python3 -c 'import sys; print(\"{0}.{1}\".format(*sys.version_info))')/site-packages\${PYTHONPATH:+:\${PYTHONPATH}}\"" >> /root/.bashrc

RUN git clone -b master https://github.com/rst-tu-dortmund/control_box_rst.git
RUN cd control_box_rst \
    && mkdir build && cd build \
    && cmake .. \
    && make -j8 -l8 \
    && make install


ENV LANG C.UTF-8
ENV LC_ALL C.UTF-8
# 安装 build_kuavo_slam_ws.sh 脚本中涉及的依赖
RUN apt-get update -y \
    && apt-get install -y \
        cmake \
        git \
        libeigen3-dev \
        libboost-all-dev \
        libyaml-cpp-dev \
        libtinyxml2-dev \
        libncurses5-dev \
        libncursesw5-dev \
        libmodbus-dev \
        libprotobuf-c-dev \
        liblcm-dev \
        libgflags-dev \
        libgoogle-glog-dev \
        liblmdb-dev \
        octovis \
        ros-noetic-tf2-sensor-msgs \
        ros-noetic-joy \
        ros-noetic-plotjuggler \
        ros-noetic-interactive-markers \
        ros-noetic-tf \
        ros-noetic-tf2-ros \
        ros-noetic-urdf \
        ros-noetic-kdl-parser \
        ros-noetic-robot-state-publisher \
        ros-noetic-rqt-graph \
        ros-noetic-realtime-tools \
        ros-noetic-ros-control \
        ros-noetic-xacro \
        ros-noetic-octomap-mapping \
        ros-noetic-octomap-rviz-plugins \
        ros-noetic-pointcloud-to-laserscan \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python3 及相关依赖（包含build_kuavo_slam_ws.sh中的依赖）
RUN apt-get update -y \
    && apt-get install -y python3-pip python3-yaml python3-distro python3-tk \
    && pip3 install --upgrade pip \
    && pip3 install soundfile librosa scipy sherpa-onnx open3d==0.13.0 \
    && rm -rf /var/lib/apt/lists/*

# other tools
RUN apt update -y \
    && apt install -y nano htop \
    && apt install -y python3-tk \
    && apt install -y glpk-utils libglpk-dev ros-noetic-joy

# set default shell to zsh
RUN chsh -s $(which zsh) 
WORKDIR /root/kuavo_ws

