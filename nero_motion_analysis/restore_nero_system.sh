#!/bin/bash

echo "=============================================="
echo " NERO Motion Evaluation System Restore"
echo "=============================================="

BACKUP_DIR=~/ros2_ws/backups
WS_DIR=~/ros2_ws

echo ""
echo "Available backup files:"
echo ""

backups=($(ls -t ${BACKUP_DIR}/nero_system_backup_*.tar.gz 2>/dev/null))

if [ ${#backups[@]} -eq 0 ]; then
    echo "No backup files found."
    exit 1
fi

for i in "${!backups[@]}"
do
    echo "$((i+1)). ${backups[$i]}"
done

echo ""
read -p "Choose backup number to restore: " choice

index=$((choice-1))

if [ $index -lt 0 ] || [ $index -ge ${#backups[@]} ]; then
    echo "Invalid choice."
    exit 1
fi

SELECTED_BACKUP=${backups[$index]}

echo ""
echo "Selected backup:"
echo "$SELECTED_BACKUP"
echo ""

read -p "This will replace current nero_description and nero_motion_analysis. Continue? (y/n): " confirm

if [ "$confirm" != "y" ]; then
    echo "Restore cancelled."
    exit 0
fi

echo ""
echo "Creating safety backup before restore..."

TIME_STR=$(date +"%Y%m%d_%H%M%S")
SAFETY_BACKUP=${BACKUP_DIR}/before_restore_backup_${TIME_STR}.tar.gz

cd ${WS_DIR}

tar -czf ${SAFETY_BACKUP} \
    src/nero_description \
    src/nero_motion_analysis

echo "Safety backup saved:"
echo "$SAFETY_BACKUP"

echo ""
echo "Removing current system files..."

rm -rf src/nero_description
rm -rf src/nero_motion_analysis

echo ""
echo "Restoring selected backup..."

tar -xzf ${SELECTED_BACKUP} -C ${WS_DIR}

echo ""
echo "Rebuilding workspace..."

cd ${WS_DIR}
colcon build --packages-select nero_description nero_motion_analysis --symlink-install
source install/setup.bash

echo ""
echo "Restore finished."
echo "Restored from:"
echo "$SELECTED_BACKUP"
echo "=============================================="
