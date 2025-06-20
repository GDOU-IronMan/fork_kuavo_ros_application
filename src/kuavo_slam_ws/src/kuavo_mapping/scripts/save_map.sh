#!/bin/bash

# 获取当前时间戳
timestamp=$(date +"%Y-%m-%d_%H-%M-%S")

# 创建目录（如果不存在）
mkdir -p ~/maps
mkdir -p ~/pcd

# 保存地图
rosrun map_server map_saver -f ~/maps/map_"$timestamp"

# 修复 YAML 中的 nan 为 0.0
yaml_file=~/maps/map_"$timestamp".yaml
if grep -q "nan" "$yaml_file"; then
    sed -i 's/nan/0.0/g' "$yaml_file"
    echo "🔧 已修复 YAML 文件中的 'nan'：$yaml_file"
else
    echo "✅ YAML 文件中没有 'nan'：$yaml_file"
fi

echo "✅ 地图已保存到 ~/maps/map_$timestamp.pgm 和 .yaml"

# 获取 PCD 文件路径
pcd_filepath=$(rospack find fast_lio)/PCD/scans.pcd

# 等待 PCD 文件生成（最多等待30秒）
echo "⏳ 等待 PCD 文件生成...， 请 Control + C 结束 build_map.launch"
timeout=30
while [ ! -f "$pcd_filepath" ] && [ $timeout -gt 0 ]; do
    sleep 1
    timeout=$((timeout-1))
    echo -n "."
done
echo ""

# 检查 PCD 文件是否存在并复制
if [ -f "$pcd_filepath" ]; then
    cp "$pcd_filepath" ~/pcd/temp_map_"$timestamp".pcd
    sleep 1
    rosrun kuavo_mapping modify_pcd.py --pcd ~/pcd/temp_map_$timestamp.pcd --output_file ~/pcd/map_$timestamp.pcd
    echo "✅ PCD 文件已保存到 ~/pcd/map_$timestamp.pcd"
else
    echo "❌ PCD 文件不存在: $pcd_filepath"
    echo "⚠️ 请确保地图构建完成后再运行此脚本"
fi