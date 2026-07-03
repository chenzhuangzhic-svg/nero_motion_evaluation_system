import glob
import os
import json

import pandas as pd


def find_latest_report_dir():
    results_dir = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/results')
    report_dirs = [
        d for d in glob.glob(os.path.join(results_dir, 'report_*'))
        if os.path.isdir(d)
    ]

    if not report_dirs:
        raise FileNotFoundError('No report folder found in results directory.')

    return max(report_dirs, key=os.path.getmtime)


def read_summary(report_dir):
    summary_path = os.path.join(report_dir, 'motion_analysis_summary.csv')

    if not os.path.exists(summary_path):
        raise FileNotFoundError(f'Summary file not found: {summary_path}')

    df = pd.read_csv(summary_path)
    return df.iloc[0].to_dict()


def read_report_info(report_dir):
    info_path = os.path.join(report_dir, 'report_info.json')

    if os.path.exists(info_path):
        with open(info_path, 'r') as f:
            return json.load(f)

    return {}


def read_metadata(report_dir):
    metadata_path = os.path.join(report_dir, 'source_metadata.json')

    if os.path.exists(metadata_path):
        with open(metadata_path, 'r') as f:
            return json.load(f)

    return {}


def fmt(value, digits=6):
    try:
        if pd.isna(value):
            return 'N/A'
        return f'{float(value):.{digits}f}'
    except Exception:
        return str(value)


def generate_html(report_dir):
    summary = read_summary(report_dir)
    report_info = read_report_info(report_dir)
    metadata = read_metadata(report_dir)

    test_name = metadata.get('test_name', 'unknown')
    test_type = metadata.get('test_type', 'unknown')
    data_source = metadata.get('data_source', 'unknown')

    if test_type == 'unknown':
        if 'workspace' in test_name:
            test_type = 'workspace'
        elif 'speed' in test_name:
            test_type = 'speed'
        elif 'posture' in test_name:
            test_type = 'posture'
        elif 'auto' in test_name:
            test_type = 'standard'

    test_purpose_map = {
        'standard': '标准综合测试，用于验证轨迹、速度、角速度和工作空间分析流程。',
        'workspace': '工作空间测试，用于扩大关节运动幅度并验证末端运动空间采样效果。',
        'speed': '速度测试，用于验证末端线速度和角速度分析流程。',
        'posture': '姿态变化测试，用于验证末端姿态变化和角速度分析流程。'
    }

    test_purpose = test_purpose_map.get(
        test_type,
        '未知测试类型，用于运动数据采集与分析流程验证。'
    )

    if 'auto' in test_name:
        test_mode = '自动预设关节轨迹实验'
        speed_note = (
            '当前阶段速度结果主要用于验证数据采集与分析流程。'
            '自动实验模式下，关节轨迹由预设函数生成，结果可用于流程验证和多次实验对比，'
            '但仍不代表真实机械臂实物性能。'
        )
    elif 'manual' in test_name:
        test_mode = '手动关节拖动实验'
        speed_note = (
            '当前阶段速度结果主要用于验证数据采集与分析流程。'
            '手动实验模式下，关节由 GUI 拖动，可能出现瞬时跳变，'
            '因此速度峰值不代表真实机械臂实物性能。'
        )
    elif data_source == 'real_robot':
        test_mode = '真实机械臂实验'
        speed_note = (
            '当前数据来源为真实机械臂。速度和角速度结果可用于实物运动性能分析，'
            '但仍需结合采样频率、控制方式、负载工况和外部测量系统进行综合判断。'
        )
    else:
        test_mode = '未知实验模式'
        speed_note = (
            '当前报告用于运动数据采集与分析流程验证。'
            '具体实验模式需要结合数据来源和实验配置判断。'
        )

    html_path = os.path.join(report_dir, 'report.html')

    html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>NERO 机械臂运动性能分析报告</title>
    <style>
        body {{
            font-family: Arial, "Microsoft YaHei", sans-serif;
            margin: 40px;
            line-height: 1.6;
            color: #222;
        }}
        h1 {{
            text-align: center;
            border-bottom: 2px solid #333;
            padding-bottom: 12px;
        }}
        h2 {{
            margin-top: 36px;
            border-left: 6px solid #444;
            padding-left: 10px;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin-top: 12px;
        }}
        th, td {{
            border: 1px solid #999;
            padding: 8px 10px;
            text-align: left;
        }}
        th {{
            background-color: #eee;
        }}
        img {{
            max-width: 90%;
            display: block;
            margin: 16px auto;
            border: 1px solid #ccc;
        }}
        .note {{
            background-color: #f7f7f7;
            padding: 12px;
            border-left: 4px solid #888;
            margin-top: 12px;
        }}
    </style>
</head>

<body>
    <h1>NERO 机械臂运动性能分析报告</h1>

    <h2>1. 实验基本信息</h2>
    <table>
        <tr><th>项目</th><th>内容</th></tr>
        <tr><td>数据来源</td><td>{data_source}</td></tr>
        <tr><td>实验名称</td><td>{test_name}</td></tr>
        <tr><td>实验模式</td><td>{test_mode}</td></tr>
        <tr><td>测试类型</td><td>{test_type}</td></tr>
        <tr><td>测试目的</td><td>{test_purpose}</td></tr>
        <tr><td>基坐标系</td><td>{metadata.get('base_frame', 'base_link')}</td></tr>
        <tr><td>末端坐标系</td><td>{metadata.get('ee_frame', 'gripper_base')}</td></tr>
        <tr><td>采样周期</td><td>{metadata.get('sample_period', 'unknown')} s</td></tr>
        <tr><td>源数据文件</td><td>{report_info.get('source_csv', 'unknown')}</td></tr>
        <tr><td>报告文件夹</td><td>{report_dir}</td></tr>
    </table>

    <h2>2. 速度分析结果</h2>
    <table>
        <tr><th>指标</th><th>数值</th></tr>
        <tr><td>记录时长</td><td>{fmt(summary.get('duration_s'))} s</td></tr>
        <tr><td>采样点数量</td><td>{summary.get('point_count')}</td></tr>
        <tr><td>最大末端线速度</td><td>{fmt(summary.get('max_speed_m_s'))} m/s</td></tr>
        <tr><td>平均末端线速度</td><td>{fmt(summary.get('mean_speed_m_s'))} m/s</td></tr>
        <tr><td>速度标准差</td><td>{fmt(summary.get('std_speed_m_s'))} m/s</td></tr>
        <tr><td>速度波动系数</td><td>{fmt(summary.get('speed_fluctuation_coefficient'))}</td></tr>
        <tr><td>最大末端角速度</td><td>{fmt(summary.get('max_angular_speed_rad_s'))} rad/s</td></tr>
        <tr><td>平均末端角速度</td><td>{fmt(summary.get('mean_angular_speed_rad_s'))} rad/s</td></tr>
        <tr><td>角速度标准差</td><td>{fmt(summary.get('std_angular_speed_rad_s'))} rad/s</td></tr>
        <tr><td>角速度波动系数</td><td>{fmt(summary.get('angular_speed_fluctuation_coefficient'))}</td></tr>
    </table>

    <div class="note">
        {speed_note}
    </div>

    <h2>3. 工作空间分析结果</h2>
    <table>
        <tr><th>方向</th><th>最小值 / m</th><th>最大值 / m</th><th>跨度 / m</th></tr>
        <tr>
            <td>X</td>
            <td>{fmt(summary.get('x_min_m'))}</td>
            <td>{fmt(summary.get('x_max_m'))}</td>
            <td>{fmt(summary.get('x_span_m'))}</td>
        </tr>
        <tr>
            <td>Y</td>
            <td>{fmt(summary.get('y_min_m'))}</td>
            <td>{fmt(summary.get('y_max_m'))}</td>
            <td>{fmt(summary.get('y_span_m'))}</td>
        </tr>
        <tr>
            <td>Z</td>
            <td>{fmt(summary.get('z_min_m'))}</td>
            <td>{fmt(summary.get('z_max_m'))}</td>
            <td>{fmt(summary.get('z_span_m'))}</td>
        </tr>
        <tr>
            <td>最大基坐标距离</td>
            <td colspan="3">{fmt(summary.get('max_distance_from_base_m'))} m</td>
        </tr>
        <tr>
            <td>平均基坐标距离</td>
            <td colspan="3">{fmt(summary.get('mean_distance_from_base_m'))} m</td>
        </tr>
    </table>

    <h2>4. 末端三维轨迹</h2>
    <img src="trajectory_3d.png" alt="trajectory_3d">

    <h2>5. 末端线速度曲线</h2>
    <img src="linear_speed.png" alt="linear_speed">

    <h2>6. 末端角速度曲线</h2>
    <img src="angular_speed.png" alt="angular_speed">

    <h2>7. 工作空间三维点云</h2>
    <img src="workspace_3d.png" alt="workspace_3d">

    <h2>8. 工作空间二维投影</h2>
    <h3>XY 平面投影</h3>
    <img src="workspace_xy.png" alt="workspace_xy">

    <h3>XZ 平面投影</h3>
    <img src="workspace_xz.png" alt="workspace_xz">

    <h3>YZ 平面投影</h3>
    <img src="workspace_yz.png" alt="workspace_yz">

    <h2>9. 阶段说明</h2>
    <div class="note">
        当前报告基于 ROS2、NERO URDF/Xacro 模型、/joint_states 与 TF 数据生成。
        当前阶段属于系统软件流程验证，后续接入真实机械臂后，可将数据源由 simulation 切换为 real_robot，
        分析模块继续用于真实运动数据的轨迹、速度、工作空间和误差评估。
    </div>
</body>
</html>
"""

    with open(html_path, 'w') as f:
        f.write(html)

    print(f'HTML report saved: {html_path}')


def main():
    report_dir = find_latest_report_dir()
    print(f'Using latest report folder: {report_dir}')
    generate_html(report_dir)


if __name__ == '__main__':
    main()
