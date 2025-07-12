#!/bin/bash
# This software is licensed under the BSD License.
# Copyright (c) 2025 Lejurobot. All rights reserved.
# 
# This script is used to build the Kuavo SLAM docker image.
# Usage:
#   ./build_kuavo_slam_docker_image.sh
#
# only save last 3 images.
# 

SCRIPT_DIR=$(dirname "$(readlink -f "$0")")
APPLICATION_DIR=$(realpath "$SCRIPT_DIR/../..") # project: kuavo-ros-control

DOCKER_IMAGE_NAME="kuavo_slam_opensource_img"
DOCKER_IMAGE_TAG="0.1.0"
DOCKER_IMAGE_OUTPUT_DIR="$ci_kuavo_slam_image_path"
DEBUG_MODE=1 # 0: normal mode, 1: debug mode
if [ $DEBUG_MODE -eq 1 ]; then
    export HTTP_PROXY=http://127.0.0.1:7890 
    export HTTPS_PROXY=http://127.0.0.1:7890 
    DOCKER_IMAGE_OUTPUT_DIR="/tmp/kuavo_slam_image"
    sudo mkdir -p $DOCKER_IMAGE_OUTPUT_DIR
fi

notify_success() {
    echo -e "\033[32m[SUCCESS] $1 \033[0m"
    # TODO: 如果有需要在这里，添加通知企微群
}

notify_fail() {
    echo -e "\033[31m[ERROR] $1 \033[0m"
    # TODO: 如果有需要在这里，添加通知企微群
}

exit_with_fail() {
    notify_fail "$1"
    exit 1
}

install_dependencies() {
    echo -e "\033[32m[INFO] Installing dependencies...\033[0m"
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        echo "Docker is not installed. Installing Docker..."
        
        # Install Docker dependencies
        sudo apt-get update
        sudo apt-get install -y \
            apt-transport-https \
            ca-certificates \
            curl \
            gnupg \
            lsb-release

        # Add Docker's official GPG key
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

        # Set up the stable repository
        echo \
            "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
            $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

        # Install Docker Engine
        sudo apt-get update
        sudo apt-get install -y docker-ce docker-ce-cli containerd.io

        # Add current user to docker group
        sudo usermod -aG docker $USER

        # Start Docker service
        sudo systemctl start docker
        sudo systemctl enable docker

        echo "Docker has been successfully installed"
    else
        echo "Docker is already installed"
    fi
}

build_image() {
    echo -e "\033[32m[INFO] Building docker image...\033[0m"
    # build the docker image
    # Get the latest version from existing docker images
    LATEST_VERSION=$(docker images $DOCKER_IMAGE_NAME --format "{{.Tag}}" | grep -E '^[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -n1)

    # If no existing version found, set to 0.1.0
    if [ -z "$LATEST_VERSION" ]; then
        DOCKER_IMAGE_TAG="0.1.0"
    else
        # Increment the patch version
        # PATTERN: MAJOR.MINOR.PATCH 当达到10时前一个版本+1
        MAJOR=$(echo $LATEST_VERSION | cut -d. -f1)
        MINOR=$(echo $LATEST_VERSION | cut -d. -f2)
        PATCH=$(echo $LATEST_VERSION | cut -d. -f3)
        # When PATCH reaches 10, increment MINOR and reset PATCH
        if [ $((PATCH + 1)) -ge 10 ]; then
            MINOR=$((MINOR + 1))
            PATCH=0
        else
            PATCH=$((PATCH + 1))
        fi
        if [ $((MINOR + 1)) -ge 10 ]; then
            MAJOR=$((MAJOR + 1))
            MINOR=0
        fi
        DOCKER_IMAGE_TAG="$MAJOR.$MINOR.$PATCH"
    fi

    echo -e "\033[32m[INFO] Building docker image $DOCKER_IMAGE_NAME:$DOCKER_IMAGE_TAG\033[0m"
    if [ ! -f $APPLICATION_DIR/src/kuavo_slam_ws/docker/build_img.sh ]; then
        exit_with_fail "Failed to find build_img.sh in $APPLICATION_DIR/src/kuavo_slam_ws/docker"
    fi
    chmod +x $APPLICATION_DIR/src/kuavo_slam_ws/docker/build_img.sh
    $APPLICATION_DIR/src/kuavo_slam_ws/docker/build_img.sh --name $DOCKER_IMAGE_NAME --tag $DOCKER_IMAGE_TAG
    ret=$? # 0: success, 1: fail
    if [ $ret -ne 0 ]; then
        exit_with_fail "Failed to build docker image $DOCKER_IMAGE_NAME:$DOCKER_IMAGE_TAG"
    fi
    echo -e "\033[32m[INFO] Successfully built docker image $DOCKER_IMAGE_NAME:$DOCKER_IMAGE_TAG\033[0m"
}

export_image() {
    echo -e "\033[32m[INFO] Exporting docker image...\033[0m"
    mkdir -p $DOCKER_IMAGE_OUTPUT_DIR
    # TODO: 在这里导出 tar
}

rm_old_images() {
    echo -e "\033[32m[INFO] Removing old images...\033[0m"
    # TODO
    # Get all versions sorted
    ALL_VERSIONS=$(docker images $DOCKER_IMAGE_NAME --format "{{.Tag}}" | grep -E '^[0-9]+\.[0-9]+\.[0-9]+$' | sort -V)
    
    # Keep only the latest 3 versions
    KEEP_COUNT=1
    TOTAL_COUNT=$(echo "$ALL_VERSIONS" | wc -l)
    
    if [ "$TOTAL_COUNT" -gt "$KEEP_COUNT" ]; then
        # Get versions to remove (all except latest 3)
        VERSIONS_TO_REMOVE=$(echo "$ALL_VERSIONS" | head -n $(($TOTAL_COUNT - $KEEP_COUNT)))
        
        # Remove old versions
        for version in $VERSIONS_TO_REMOVE; do
            echo "Removing old image: $DOCKER_IMAGE_NAME:$version"
            # Check if image is being used by any container
            if docker ps -a --format '{{.Image}}' | grep -q "^$DOCKER_IMAGE_NAME:$version$"; then
                # 有用户使用这个镜像，不要删除
                echo -e "\033[33mSkipping removal of $DOCKER_IMAGE_NAME:$version as it is being used by containers\033[0m"
                continue
            fi
            docker rmi "$DOCKER_IMAGE_NAME:$version"
        done
    else
        echo "No old images to remove (total versions: $TOTAL_COUNT)"
    fi

    echo -e "\033[32m[INFO] Successfully removed old images\033[0m"
    echo -e "-------------------------------------------------------"
    echo -e "\033[33m[INFO] Remaining images:\033[0m"
    docker images $DOCKER_IMAGE_NAME | sort -V
    echo -e "-------------------------------------------------------"
}

main() {
    echo "SCRIPT_DIR: $SCRIPT_DIR"
    echo "APPLICATION_DIR: $APPLICATION_DIR"
    install_dependencies
    build_image
    export_image
    rm_old_images
    notify_success "Successfully exported docker image"
    exit 0
}

#################
main
#################

