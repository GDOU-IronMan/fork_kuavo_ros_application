#!/usr/bin/env sh
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPOSITORY_NAME="kuavo_slam_opensource_img"
TAG="0.1.0"

cd "$SCRIPT_DIR" || exit
rm -rf .tls
cp -r ../src/ros-foxglove-bridge/tls .tls
docker build -t $REPOSITORY_NAME:$TAG .
