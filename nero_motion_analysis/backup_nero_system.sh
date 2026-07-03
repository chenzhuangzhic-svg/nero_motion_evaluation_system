#!/bin/bash

echo "=============================================="
echo " NERO Motion Evaluation System Backup"
echo "=============================================="

BACKUP_DIR=~/ros2_ws/backups
TIME_STR=$(date +"%Y%m%d_%H%M%S")
VERSION_NAME=V0.8.1
BACKUP_FILE=${BACKUP_DIR}/nero_system_backup_${VERSION_NAME}_${TIME_STR}.tar.gz

mkdir -p ${BACKUP_DIR}

echo ""
echo "Backup file:"
echo "${BACKUP_FILE}"
echo ""

cd ~/ros2_ws

tar -czf ${BACKUP_FILE} \
    src/nero_description \
    src/nero_motion_analysis

echo ""
echo "Backup finished."
echo "Saved to:"
echo "${BACKUP_FILE}"
echo "=============================================="
