import os
import glob
import shutil

import pandas as pd


def check_path(path, description, is_dir=False):
    if is_dir:
        ok = os.path.isdir(path)
    else:
        ok = os.path.exists(path)

    if ok:
        print(f'[OK] {description}: {path}')
    else:
        print(f'[MISSING] {description}: {path}')

    return ok


def check_command(command):
    ok = shutil.which(command) is not None

    if ok:
        print(f'[OK] Command found: {command}')
    else:
        print(f'[MISSING] Command not found: {command}')

    return ok


def check_latest_csv(data_dir):
    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))

    csv_files = [
        f for f in csv_files
        if 'summary' not in os.path.basename(f)
        and 'analysis' not in os.path.basename(f)
    ]

    if not csv_files:
        print('[WARN] No motion CSV data found in data folder.')
        return False

    latest_csv = max(csv_files, key=os.path.getmtime)
    print(f'[OK] Latest motion CSV: {latest_csv}')

    required_columns = [
        'time_sec',
        'x',
        'y',
        'z',
        'qx',
        'qy',
        'qz',
        'qw'
    ]

    try:
        df = pd.read_csv(latest_csv)

        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            print(f'[WARN] CSV missing columns: {missing_columns}')
            return False

        print(f'[OK] CSV columns valid. Point count: {len(df)}')
        return True

    except Exception as e:
        print(f'[ERROR] Failed to read CSV: {e}')
        return False


def check_report_folders(results_dir):
    report_dirs = [
        d for d in glob.glob(os.path.join(results_dir, 'report_*'))
        if os.path.isdir(d)
    ]

    if not report_dirs:
        print('[WARN] No report folder found in results folder.')
        return False

    latest_report = max(report_dirs, key=os.path.getmtime)
    print(f'[OK] Latest report folder: {latest_report}')

    expected_files = [
        'source_data.csv',
        'trajectory_3d.png',
        'linear_speed.png',
        'angular_speed.png',
        'workspace_3d.png',
        'workspace_xy.png',
        'workspace_xz.png',
        'workspace_yz.png',
        'motion_analysis_summary.csv',
        'motion_analysis_summary.txt',
        'report.html'
    ]

    for file_name in expected_files:
        check_path(
            os.path.join(latest_report, file_name),
            f'Report file {file_name}'
        )

    return True


def main():
    print('==============================================')
    print(' NERO Motion Evaluation System Check')
    print('==============================================')

    home = os.path.expanduser('~')
    ws_dir = os.path.join(home, 'ros2_ws')

    nero_description_dir = os.path.join(
        ws_dir,
        'src',
        'nero_description'
    )

    nero_motion_dir = os.path.join(
        ws_dir,
        'src',
        'nero_motion_analysis'
    )

    data_dir = os.path.join(nero_motion_dir, 'data')
    results_dir = os.path.join(nero_motion_dir, 'results')

    print('\n[1] Basic commands')
    check_command('ros2')
    check_command('colcon')
    check_command('python3')

    print('\n[2] Workspace and packages')
    check_path(ws_dir, 'ROS2 workspace', is_dir=True)
    check_path(nero_description_dir, 'NERO description package', is_dir=True)
    check_path(nero_motion_dir, 'NERO motion analysis package', is_dir=True)

    print('\n[3] NERO description files')
    check_path(
        os.path.join(nero_description_dir, 'urdf'),
        'URDF folder',
        is_dir=True
    )
    check_path(
        os.path.join(nero_description_dir, 'meshes'),
        'Meshes folder',
        is_dir=True
    )
    check_path(
        os.path.join(nero_description_dir, 'launch', 'display.launch.py'),
        'Display launch file'
    )
    check_path(
        os.path.join(nero_description_dir, 'rviz', 'nero_display.rviz'),
        'RViz config file'
    )

    print('\n[4] Motion analysis files')
    check_path(
        os.path.join(nero_motion_dir, 'launch', 'record_system.launch.py'),
        'Record system launch file'
    )
    check_path(
        os.path.join(nero_motion_dir, 'launch', 'auto_test.launch.py'),
        'Auto test launch file'
    )
    check_path(
        os.path.join(nero_motion_dir, 'config', 'record_config.yaml'),
        'Record config file'
    )
    check_path(
        os.path.join(nero_motion_dir, 'config', 'auto_motion_config.yaml'),
        'Auto motion config file'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_motion_analysis', 'motion_recorder.py'),
        'Motion recorder script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_motion_analysis', 'auto_joint_motion_player.py'),
        'Auto joint motion player script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_motion_analysis', 'generate_motion_report.py'),
        'Motion report generator script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_motion_analysis', 'generate_html_report.py'),
        'HTML report generator script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_motion_analysis', 'system_check.py'),
        'System check script'
    )

    print('\n[5] System scripts')
    check_path(
        os.path.join(nero_motion_dir, 'run_experiment.sh'),
        'Manual experiment script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'run_auto_experiment.sh'),
        'Auto experiment script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'nero_system_menu.sh'),
        'System menu script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'backup_nero_system.sh'),
        'System backup script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'restore_nero_system.sh'),
        'System restore script'
    )
    check_path(
        os.path.join(nero_motion_dir, 'VERSION.txt'),
        'System version file'
    )
    
    print('\n[6] Backup folder')
    check_path(
        os.path.join(ws_dir, 'backups'),
        'Backup folder',
        is_dir=True
    )
    
    print('\n[7] Data and results')
    check_path(data_dir, 'Data folder', is_dir=True)
    check_path(results_dir, 'Results folder', is_dir=True)
    check_latest_csv(data_dir)
    check_report_folders(results_dir)

    print('\n==============================================')
    print(' Check finished.')
    print('==============================================')


if __name__ == '__main__':
    main()
