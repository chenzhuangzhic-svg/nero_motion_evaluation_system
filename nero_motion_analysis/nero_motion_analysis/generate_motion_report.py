import os
import glob
import json
import shutil
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def setup_chinese_font():
    import os
    import matplotlib.font_manager as fm

    font_paths = [
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
        '/usr/share/fonts/truetype/arphic/ukai.ttc',
        '/usr/share/fonts/truetype/arphic/uming.ttc',
    ]

    selected_font = None

    for font_path in font_paths:
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)
            selected_font = fm.FontProperties(fname=font_path).get_name()
            break

    if selected_font is None:
        selected_font = 'DejaVu Sans'
        print('警告：未找到中文字体，图表中文可能显示为方块。')
    else:
        print(f'使用中文字体：{selected_font}')

    plt.rcParams['font.sans-serif'] = [selected_font]
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['axes.unicode_minus'] = False


def find_latest_csv():
    data_dir = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/data')
    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))

    if not csv_files:
        raise FileNotFoundError('未找到运动数据 CSV 文件。')

    return max(csv_files, key=os.path.getmtime)


def read_metadata(csv_path):
    candidates = [
        csv_path.replace('.csv', '_metadata.json'),
        csv_path.replace('.csv', '.json')
    ]

    for path in candidates:
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f), path

    return {}, None


def prepare_dataframe(csv_path, metadata):
    df = pd.read_csv(csv_path)

    if 'time_sec' not in df.columns and 'time' in df.columns:
        df['time_sec'] = df['time']

    if 'time_sec' not in df.columns:
        sample_period = float(metadata.get('sample_period', 0.05))
        df['time_sec'] = np.arange(len(df)) * sample_period

    required_position_cols = ['x', 'y', 'z']
    for col in required_position_cols:
        if col not in df.columns:
            raise ValueError(f'CSV 文件中缺少末端位置列：{col}')

    return df


def create_report_dir(csv_path):
    results_dir = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/results')
    os.makedirs(results_dir, exist_ok=True)

    csv_name = os.path.splitext(os.path.basename(csv_path))[0]
    time_tag = datetime.now().strftime('%Y%m%d_%H%M%S')

    report_dir = os.path.join(
        results_dir,
        f'report_{csv_name}_analysis_{time_tag}'
    )

    os.makedirs(report_dir, exist_ok=True)
    return report_dir


def compute_linear_speed(df):
    t = df['time_sec'].to_numpy()
    p = df[['x', 'y', 'z']].to_numpy()

    if len(df) < 2:
        return np.array([0.0]), np.array([0.0])

    dt = np.diff(t)
    dt[dt <= 0] = np.nan

    dp = np.diff(p, axis=0)
    distance = np.linalg.norm(dp, axis=1)
    speed = distance / dt

    speed = np.nan_to_num(speed, nan=0.0, posinf=0.0, neginf=0.0)
    time_mid = t[1:]

    return time_mid, speed


def quaternion_angle(q1, q2):
    q1 = np.asarray(q1, dtype=float)
    q2 = np.asarray(q2, dtype=float)

    n1 = np.linalg.norm(q1)
    n2 = np.linalg.norm(q2)

    if n1 == 0 or n2 == 0:
        return 0.0

    q1 = q1 / n1
    q2 = q2 / n2

    dot = abs(float(np.dot(q1, q2)))
    dot = np.clip(dot, -1.0, 1.0)

    return 2.0 * np.arccos(dot)


def compute_angular_speed(df):
    quat_cols = ['qx', 'qy', 'qz', 'qw']

    if not all(col in df.columns for col in quat_cols):
        if len(df) < 2:
            return np.array([0.0]), np.array([0.0])
        return df['time_sec'].to_numpy()[1:], np.zeros(len(df) - 1)

    t = df['time_sec'].to_numpy()
    q = df[quat_cols].to_numpy()

    if len(df) < 2:
        return np.array([0.0]), np.array([0.0])

    dt = np.diff(t)
    dt[dt <= 0] = np.nan

    angles = []
    for i in range(len(q) - 1):
        angles.append(quaternion_angle(q[i], q[i + 1]))

    angles = np.asarray(angles)
    angular_speed = angles / dt
    angular_speed = np.nan_to_num(angular_speed, nan=0.0, posinf=0.0, neginf=0.0)

    time_mid = t[1:]

    return time_mid, angular_speed


def save_trajectory_3d(df, report_dir):
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection='3d')

    ax.plot(df['x'], df['y'], df['z'], linewidth=2)
    ax.scatter(df['x'].iloc[0], df['y'].iloc[0], df['z'].iloc[0], s=40, label='起点')
    ax.scatter(df['x'].iloc[-1], df['y'].iloc[-1], df['z'].iloc[-1], s=40, label='终点')

    ax.set_title('末端执行器三维运动轨迹')
    ax.set_xlabel('X 方向 / m')
    ax.set_ylabel('Y 方向 / m')
    ax.set_zlabel('Z 方向 / m')
    ax.legend()

    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'trajectory_3d.png'), dpi=300)
    plt.close()


def save_linear_speed_plot(time_speed, speed, report_dir):
    plt.figure(figsize=(8, 5))
    plt.plot(time_speed, speed, linewidth=2)

    plt.title('末端执行器线速度曲线')
    plt.xlabel('时间 / s')
    plt.ylabel('线速度 / (m/s)')
    plt.grid(True)

    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'linear_speed.png'), dpi=300)
    plt.close()


def save_angular_speed_plot(time_angular, angular_speed, report_dir):
    plt.figure(figsize=(8, 5))
    plt.plot(time_angular, angular_speed, linewidth=2)

    plt.title('末端执行器角速度曲线')
    plt.xlabel('时间 / s')
    plt.ylabel('角速度 / (rad/s)')
    plt.grid(True)

    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'angular_speed.png'), dpi=300)
    plt.close()


def save_workspace_3d(df, report_dir):
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection='3d')

    ax.scatter(df['x'], df['y'], df['z'], s=10)

    ax.set_title('末端工作空间三维点云')
    ax.set_xlabel('X 方向 / m')
    ax.set_ylabel('Y 方向 / m')
    ax.set_zlabel('Z 方向 / m')

    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'workspace_3d.png'), dpi=300)
    plt.close()


def save_workspace_projection(df, report_dir, x_col, y_col, filename, title, x_label, y_label):
    plt.figure(figsize=(6, 6))
    plt.scatter(df[x_col], df[y_col], s=10)

    plt.title(title)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.grid(True)
    plt.axis('equal')

    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, filename), dpi=300)
    plt.close()


def compute_summary(df, speed, angular_speed):
    duration = float(df['time_sec'].iloc[-1] - df['time_sec'].iloc[0]) if len(df) > 1 else 0.0

    x_min = float(df['x'].min())
    x_max = float(df['x'].max())
    y_min = float(df['y'].min())
    y_max = float(df['y'].max())
    z_min = float(df['z'].min())
    z_max = float(df['z'].max())

    distance_from_base = np.sqrt(
        df['x'].to_numpy() ** 2 +
        df['y'].to_numpy() ** 2 +
        df['z'].to_numpy() ** 2
    )

    mean_speed = float(np.mean(speed)) if len(speed) > 0 else 0.0
    std_speed = float(np.std(speed)) if len(speed) > 0 else 0.0

    mean_angular_speed = float(np.mean(angular_speed)) if len(angular_speed) > 0 else 0.0
    std_angular_speed = float(np.std(angular_speed)) if len(angular_speed) > 0 else 0.0

    summary = {
        'duration_s': duration,
        'point_count': int(len(df)),

        'max_speed_m_s': float(np.max(speed)) if len(speed) > 0 else 0.0,
        'mean_speed_m_s': mean_speed,
        'std_speed_m_s': std_speed,
        'speed_fluctuation_coefficient': std_speed / mean_speed if mean_speed > 1e-12 else 0.0,

        'max_angular_speed_rad_s': float(np.max(angular_speed)) if len(angular_speed) > 0 else 0.0,
        'mean_angular_speed_rad_s': mean_angular_speed,
        'std_angular_speed_rad_s': std_angular_speed,
        'angular_speed_fluctuation_coefficient': (
            std_angular_speed / mean_angular_speed if mean_angular_speed > 1e-12 else 0.0
        ),

        'x_min_m': x_min,
        'x_max_m': x_max,
        'x_span_m': x_max - x_min,

        'y_min_m': y_min,
        'y_max_m': y_max,
        'y_span_m': y_max - y_min,

        'z_min_m': z_min,
        'z_max_m': z_max,
        'z_span_m': z_max - z_min,

        'max_distance_from_base_m': float(np.max(distance_from_base)),
        'mean_distance_from_base_m': float(np.mean(distance_from_base)),
    }

    return summary


def save_summary(summary, report_dir):
    summary_path = os.path.join(report_dir, 'motion_analysis_summary.csv')
    pd.DataFrame([summary]).to_csv(summary_path, index=False)
    return summary_path


def save_report_info(csv_path, report_dir):
    info = {
        'source_csv': csv_path,
        'report_dir': report_dir,
        'generated_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'image_files': [
            'trajectory_3d.png',
            'linear_speed.png',
            'angular_speed.png',
            'workspace_3d.png',
            'workspace_xy.png',
            'workspace_xz.png',
            'workspace_yz.png'
        ]
    }

    info_path = os.path.join(report_dir, 'report_info.json')
    with open(info_path, 'w') as f:
        json.dump(info, f, indent=4)

    return info_path


def copy_metadata(metadata_path, report_dir):
    if metadata_path and os.path.exists(metadata_path):
        shutil.copy(metadata_path, os.path.join(report_dir, 'source_metadata.json'))
    else:
        empty_metadata_path = os.path.join(report_dir, 'source_metadata.json')
        with open(empty_metadata_path, 'w') as f:
            json.dump({}, f, indent=4)


def generate_motion_report():
    setup_chinese_font()

    csv_path = find_latest_csv()
    metadata, metadata_path = read_metadata(csv_path)

    print(f'使用最新数据文件：{csv_path}')

    df = prepare_dataframe(csv_path, metadata)
    report_dir = create_report_dir(csv_path)

    print(f'生成报告文件夹：{report_dir}')

    time_speed, speed = compute_linear_speed(df)
    time_angular, angular_speed = compute_angular_speed(df)

    save_trajectory_3d(df, report_dir)
    save_linear_speed_plot(time_speed, speed, report_dir)
    save_angular_speed_plot(time_angular, angular_speed, report_dir)
    save_workspace_3d(df, report_dir)

    save_workspace_projection(
        df,
        report_dir,
        'x',
        'y',
        'workspace_xy.png',
        '工作空间 XY 平面投影',
        'X 方向 / m',
        'Y 方向 / m'
    )

    save_workspace_projection(
        df,
        report_dir,
        'x',
        'z',
        'workspace_xz.png',
        '工作空间 XZ 平面投影',
        'X 方向 / m',
        'Z 方向 / m'
    )

    save_workspace_projection(
        df,
        report_dir,
        'y',
        'z',
        'workspace_yz.png',
        '工作空间 YZ 平面投影',
        'Y 方向 / m',
        'Z 方向 / m'
    )

    summary = compute_summary(df, speed, angular_speed)

    save_summary(summary, report_dir)
    save_report_info(csv_path, report_dir)
    copy_metadata(metadata_path, report_dir)

    print('运动分析报告生成完成。')
    print(f'报告目录：{report_dir}')


def main():
    generate_motion_report()


if __name__ == '__main__':
    main()
