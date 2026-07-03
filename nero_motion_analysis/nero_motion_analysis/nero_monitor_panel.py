import os
import math
import glob
import time
import signal
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


WORKSPACE_DIR = os.path.expanduser('~/ros2_ws')
PACKAGE_DIR = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis')


class NeroMonitorNode(Node):
    def __init__(self):
        super().__init__('nero_monitor_panel')

        self.joint_names = [
            'joint1', 'joint2', 'joint3', 'joint4',
            'joint5', 'joint6', 'joint7'
        ]

        self.latest_joint_deg = {name: None for name in self.joint_names}
        self.has_joint_state = False
        self.last_joint_state_time = None

        self.subscription = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )

    def joint_state_callback(self, msg):
        name_to_pos = dict(zip(msg.name, msg.position))

        for joint_name in self.joint_names:
            if joint_name in name_to_pos:
                self.latest_joint_deg[joint_name] = math.degrees(name_to_pos[joint_name])

        self.has_joint_state = True
        self.last_joint_state_time = time.time()


class NeroMonitorPanel:
    def __init__(self, ros_node):
        self.ros_node = ros_node
        self.record_process = None
        self.display_process = None

        self.root = tk.Tk()
        self.root.title('NERO 机械臂上位机监测与记录界面 V0.7')
        self.root.geometry('1050x760')
        self.root.minsize(980, 700)
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

        self.create_widgets()
        self.update_ui()
        
        # 上位机打开后自动启动真实机械臂实时状态系统
        self.root.after(1000, self.auto_start_realtime_display)

    def create_widgets(self):
        title = tk.Label(
            self.root,
            text='NERO 机械臂上位机监测与记录界面 V0.7',
            font=('Arial', 18, 'bold')
        )
        title.pack(pady=10)

        status_frame = ttk.LabelFrame(self.root, text='系统状态')
        status_frame.pack(fill='x', padx=20, pady=8)

        self.can_status_var = tk.StringVar(value='CAN 状态：未检查')
        self.can_data_var = tk.StringVar(value='CAN 数据：未检查')
        self.joint_state_var = tk.StringVar(value='/joint_states：等待数据')
        self.record_status_var = tk.StringVar(value='记录状态：未记录')

        tk.Label(status_frame, textvariable=self.can_status_var, anchor='w').pack(fill='x', padx=10, pady=3)
        tk.Label(status_frame, textvariable=self.can_data_var, anchor='w').pack(fill='x', padx=10, pady=3)
        tk.Label(status_frame, textvariable=self.joint_state_var, anchor='w').pack(fill='x', padx=10, pady=3)
        tk.Label(status_frame, textvariable=self.record_status_var, anchor='w').pack(fill='x', padx=10, pady=3)

        control_frame = ttk.LabelFrame(self.root, text='功能按钮')
        control_frame.pack(fill='x', padx=20, pady=8)

        row1 = tk.Frame(control_frame)
        row1.pack(fill='x', padx=10, pady=6)

        tk.Button(
            row1,
            text='刷新 CAN 状态',
            command=self.check_can_status,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row1,
            text='刷新实时显示',
            command=self.refresh_realtime_display,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row1,
            text='实验前初始化 CAN',
            command=self.open_can_setup_terminal,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row1,
            text='CAN 掉线帮助',
            command=self.show_can_help,
            width=18
        ).pack(side='left', padx=5)

        row2 = tk.Frame(control_frame)
        row2.pack(fill='x', padx=10, pady=6)

        tk.Button(
            row2,
            text='开始真实记录',
            command=self.start_recording,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row2,
            text='停止真实记录',
            command=self.stop_recording,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row2,
            text='一键生成中文报告',
            command=self.generate_chinese_report,
            width=18
        ).pack(side='left', padx=5)

        tk.Button(
            row2,
            text='打开最新报告',
            command=self.open_latest_report,
            width=18
        ).pack(side='left', padx=5)

        joint_frame = ttk.LabelFrame(self.root, text='关节角度实时显示')
        joint_frame.pack(fill='x', padx=20, pady=8)

        self.joint_value_vars = {}

        header = tk.Frame(joint_frame)
        header.pack(fill='x', padx=10, pady=4)

        tk.Label(header, text='关节', width=14, font=('Arial', 11, 'bold')).pack(side='left')
        tk.Label(header, text='角度 / deg', width=20, font=('Arial', 11, 'bold')).pack(side='left')

        for joint_name in self.ros_node.joint_names:
            row = tk.Frame(joint_frame)
            row.pack(fill='x', padx=10, pady=3)

            tk.Label(row, text=joint_name, width=14).pack(side='left')

            var = tk.StringVar(value='等待数据')
            self.joint_value_vars[joint_name] = var

            tk.Label(row, textvariable=var, width=20).pack(side='left')

        log_frame = ttk.LabelFrame(self.root, text='运行日志')
        log_frame.pack(fill='both', expand=True, padx=20, pady=8)

        self.log_text = tk.Text(log_frame, height=9)
        self.log_text.pack(fill='both', expand=True, padx=8, pady=8)

        note_frame = ttk.LabelFrame(self.root, text='安全说明')
        note_frame.pack(fill='x', padx=20, pady=8)

        note_text = (
            '1. 当前 V0.7 界面只用于状态监测、数据记录和报告生成，不向机械臂发送运动控制命令。\n'
            '2. 上位机打开后会尝试启动真实机械臂实时显示系统。\n'
            '3. 点击“开始真实记录”后，再去网页端或 SDK 端小幅操作机械臂；完成后点击“停止真实记录”。\n'
            '4. 实验过程中不要随意执行 can0 down/up。'
        )

        tk.Label(note_frame, text=note_text, justify='left', anchor='w').pack(fill='x', padx=10, pady=6)

    def append_log(self, text):
        self.root.after(0, self._append_log_safe, text)

    def _append_log_safe(self, text):
        self.log_text.insert('end', text)
        self.log_text.see('end')

    def start_process(self, command, label):
        self.append_log(f'\n========== {label} ==========\n')
        self.append_log(command + '\n')

        process = subprocess.Popen(
            ['bash', '-lc', command],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors='replace',
            bufsize=1,
            preexec_fn=os.setsid
        )

        threading.Thread(
            target=self.stream_process_output,
            args=(process, label),
            daemon=True
        ).start()

        return process

    def stream_process_output(self, process, label):
        try:
            for line in process.stdout:
                self.append_log(line)
        except Exception as e:
            self.append_log(f'\n读取 {label} 输出时出错：{e}\n')

        process.wait()
        self.append_log(f'\n[{label}] 进程已结束，返回码：{process.returncode}\n')

    def stop_process(self, process, label):
        if process is None:
            self.append_log(f'\n[{label}] 当前没有运行。\n')
            return None

        if process.poll() is not None:
            self.append_log(f'\n[{label}] 已经结束。\n')
            return None

        self.append_log(f'\n正在停止 {label}...\n')

        try:
            os.killpg(os.getpgid(process.pid), signal.SIGINT)
            process.wait(timeout=8)
            self.append_log(f'{label} 已停止。\n')
        except subprocess.TimeoutExpired:
            self.append_log(f'{label} 未正常停止，准备强制结束。\n')
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
        except Exception as e:
            self.append_log(f'停止 {label} 时出错：{e}\n')

        return None

    def get_joint_state_publisher_count(self):
        command = (
            f'source {WORKSPACE_DIR}/install/setup.bash && '
            f'ros2 topic info /joint_states -v'
        )

        try:
            result = subprocess.run(
                ['bash', '-lc', command],
                capture_output=True,
                text=True,
                errors='replace',
                timeout=5
            )

            output = result.stdout + result.stderr

            for line in output.splitlines():
                if 'Publisher count:' in line:
                    try:
                        return int(line.split(':')[-1].strip())
                    except Exception:
                        return -1

            if 'Unknown topic' in output:
                return 0

            return -1

        except Exception as e:
            self.append_log(f'\n检查 /joint_states 发布者数量失败：{e}\n')
            return -1

    def auto_start_realtime_display(self):
        threading.Thread(
            target=self._auto_start_realtime_display_thread,
            daemon=True
        ).start()

    def refresh_realtime_display(self):
        if self.record_process is not None and self.record_process.poll() is None:
            messagebox.showwarning(
                '禁止操作',
                '真实记录正在运行中，不建议刷新实时显示。\n请先停止真实记录。'
            )
            return

        self.append_log('\n手动刷新实时显示...\n')

        count = self.get_joint_state_publisher_count()

        if count == 1:
            self.append_log('/joint_states 当前已有 1 个发布者，实时显示正常，不重复启动。\n')
            messagebox.showinfo(
                '实时显示正常',
                '/joint_states 当前已有 1 个发布者。\n实时显示系统已经在运行。'
            )
            return

        if count >= 2:
            self.append_log(
                f'/joint_states 当前有 {count} 个发布者，存在重复发布风险。\n'
                '请先关闭多余的 real_robot_display 或 nero_real_joint_state_publisher。\n'
            )
            messagebox.showwarning(
                '重复发布风险',
                f'/joint_states 当前有 {count} 个发布者。\n\n'
                '这会导致关节状态跳变。\n'
                '请先关闭多余节点，再刷新实时显示。'
            )
            return

        self.append_log('/joint_states 当前没有发布者，准备启动实时显示系统...\n')
        self.auto_start_realtime_display()
        
    def _auto_start_realtime_display_thread(self):
        self.append_log('\n正在检查实时状态系统...\n')

        count = self.get_joint_state_publisher_count()

        if count == 1:
            self.append_log('/joint_states 已有 1 个发布者，实时状态系统已经在运行。\n')
            return

        if count >= 2:
            self.append_log(
                f'/joint_states 当前有 {count} 个发布者，存在重复发布风险。\n'
                '建议先关闭重复节点，再重新打开上位机。\n'
            )
            self.root.after(
                0,
                messagebox.showwarning,
                '警告',
                f'/joint_states 当前有 {count} 个发布者，可能导致状态跳变。请先关闭重复节点。'
            )
            return

        self.append_log('/joint_states 当前没有发布者，准备自动启动真实机械臂 RViz 同步显示...\n')

        command = (
            f'source {WORKSPACE_DIR}/install/setup.bash && '
            f'ros2 launch nero_motion_analysis real_robot_display.launch.py'
        )

        self.display_process = self.start_process(command, '真实机械臂实时状态与 RViz 显示')
        
    def open_can_setup_terminal(self):
        if self.record_process is not None and self.record_process.poll() is None:
            messagebox.showwarning(
                '禁止操作',
                '真实记录正在运行中，不能初始化 CAN。\n请先停止真实记录。'
            )
            return

        confirm = messagebox.askyesno(
            '安全确认',
            '初始化 CAN 会执行 can0 down/up，可能中断真实机械臂通信。\n\n'
            '请确认机械臂已经安全静止，且不是运动过程中操作。\n\n'
            '是否继续？'
        )

        if not confirm:
            self.append_log('\n已取消 CAN 初始化。\n')
            return

        script_path = os.path.join(PACKAGE_DIR, 'nero_can_setup_safe.sh')

        if not os.path.exists(script_path):
            messagebox.showerror(
                '错误',
                f'未找到 CAN 初始化脚本：\n{script_path}'
            )
            return

        self.append_log('\n正在打开 CAN 安全初始化终端...\n')

        try:
            subprocess.Popen([
                'gnome-terminal',
                '--',
                'bash',
                '-lc',
                f'{script_path}; echo; read -p "按 Enter 关闭此窗口..."'
            ])
        except Exception as e:
            self.append_log(f'\n无法打开独立终端：{e}\n')
            messagebox.showerror(
                '错误',
                '无法打开独立终端。\n\n'
                '请手动运行：\n'
                f'{script_path}'
            )

    def show_can_help(self):
        help_text = (
            'NERO CAN 掉线恢复建议：\n\n'
            '1. 平时只点“刷新 CAN 状态”，不要随便 down/up can0。\n'
            '2. 如果设置波特率出现 Connection timed out，优先拔插 USB-CAN，并在 VMware 中重新连接到 Ubuntu。\n'
            '3. 如果出现 Device or resource busy，说明 can0 可能还在 UP 或有程序占用。\n'
            '4. 机械臂使能或运动过程中，不要执行 sudo ip link set can0 down。\n'
            '5. 确认 candump can0 有数据后，再启动 ROS2 / 上位机。'
        )

        messagebox.showinfo('CAN 掉线帮助', help_text)
    def check_can_status(self):
        threading.Thread(target=self._check_can_status_thread, daemon=True).start()

    def _check_can_status_thread(self):
        self.append_log('\n正在检查 CAN 状态...\n')

        try:
            result = subprocess.run(
                ['ip', '-details', 'link', 'show', 'can0'],
                capture_output=True,
                text=True,
                timeout=3
            )

            output = result.stdout + result.stderr

            if result.returncode != 0:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：未找到 can0')
                self.root.after(0, self.can_data_var.set, 'CAN 数据：无法读取')
                self.append_log(output + '\n')
                return

            if 'can state ERROR-ACTIVE' in output:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：正常，ERROR-ACTIVE，波特率 1000000')
            elif 'ERROR-WARNING' in output:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：警告，ERROR-WARNING')
            elif 'ERROR-PASSIVE' in output:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：异常，ERROR-PASSIVE')
            elif 'BUS-OFF' in output:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：异常，BUS-OFF')
            else:
                self.root.after(0, self.can_status_var.set, 'CAN 状态：已读取，但状态不明确')

            self.append_log(output + '\n')

            can_result = subprocess.run(
                ['bash', '-lc', 'timeout 3 candump can0'],
                capture_output=True,
                text=True,
                errors='replace',
                timeout=5
            )

            can_output = can_result.stdout.strip()

            if can_output:
                lines = can_output.splitlines()
                self.root.after(0, self.can_data_var.set, f'CAN 数据：正常，3秒内收到 {len(lines)} 帧')
                self.append_log('\nCAN 数据示例：\n')
                self.append_log('\n'.join(lines[:10]) + '\n')
            else:
                self.root.after(0, self.can_data_var.set, 'CAN 数据：未收到数据，请检查网页 CAN 推送或接线')
                self.append_log('\n3 秒内没有收到 CAN 数据。\n')

        except Exception as e:
            self.root.after(0, self.can_status_var.set, f'CAN 状态：检查失败，{e}')
            self.append_log(f'\nCAN 检查失败：{e}\n')

    def start_recording(self):
        if self.record_process is not None and self.record_process.poll() is None:
            messagebox.showinfo('提示', '真实记录已经在运行。')
            return

        command = (
            f'source {WORKSPACE_DIR}/install/setup.bash && '
            f'ros2 launch nero_motion_analysis real_robot_record_only.launch.py'
        )

        self.record_process = self.start_process(command, '真实机械臂记录')
        self.record_status_var.set('记录状态：记录中')

    def stop_recording(self):
        self.record_process = self.stop_process(self.record_process, '真实机械臂记录')
        self.record_status_var.set('记录状态：已停止，可生成报告')

    def generate_chinese_report(self):
        if self.record_process is not None and self.record_process.poll() is None:
            messagebox.showwarning('提示', '请先停止真实记录，再生成报告。')
            return

        command = (
            f'source {WORKSPACE_DIR}/install/setup.bash && '
            f'ros2 run nero_motion_analysis generate_motion_report && '
            f'ros2 run nero_motion_analysis generate_html_report'
        )

        threading.Thread(
            target=self._run_report_command,
            args=(command,),
            daemon=True
        ).start()

    def _run_report_command(self, command):
        self.append_log('\n========== 生成中文报告 ==========\n')
        self.append_log(command + '\n')

        try:
            result = subprocess.run(
                ['bash', '-lc', command],
                capture_output=True,
                text=True,
                errors='replace'
            )

            self.append_log(result.stdout)
            self.append_log(result.stderr)

            if result.returncode == 0:
                self.append_log('\n中文报告生成完成。\n')
                self.root.after(0, messagebox.showinfo, '完成', '中文报告生成完成。')
            else:
                self.append_log(f'\n报告生成失败，返回码：{result.returncode}\n')
                self.root.after(0, messagebox.showerror, '错误', '报告生成失败，请查看运行日志。')

        except Exception as e:
            self.append_log(f'\n生成报告时出错：{e}\n')
            self.root.after(0, messagebox.showerror, '错误', f'生成报告时出错：{e}')

    def open_latest_report(self):
        report_dirs = glob.glob(os.path.join(PACKAGE_DIR, 'results', 'report_*'))

        valid_reports = []

        for d in report_dirs:
            html_path = os.path.join(d, 'report.html')
            if os.path.exists(html_path):
                valid_reports.append(html_path)

        if not valid_reports:
            messagebox.showwarning('提示', '没有找到 report.html。')
            return

        latest_report = max(valid_reports, key=os.path.getmtime)

        self.append_log(f'\n正在打开最新报告：{latest_report}\n')
        subprocess.Popen(['xdg-open', latest_report])

    def update_ui(self):
        now = time.time()

        if self.ros_node.has_joint_state and self.ros_node.last_joint_state_time is not None:
            age = now - self.ros_node.last_joint_state_time

            if age < 2.0:
                self.joint_state_var.set(f'/joint_states：正常，最近更新 {age:.1f} s 前')
            else:
                self.joint_state_var.set(f'/joint_states：超过 {age:.1f} s 未更新，请检查真实显示节点或 CAN 数据')
        else:
            self.joint_state_var.set('/joint_states：等待数据，请先启动真实机械臂 RViz 同步显示')

        for joint_name, var in self.joint_value_vars.items():
            value = self.ros_node.latest_joint_deg.get(joint_name)

            if value is None:
                var.set('等待数据')
            else:
                var.set(f'{value:.3f}')

        if self.record_process is not None and self.record_process.poll() is None:
            self.record_status_var.set('记录状态：记录中')
        elif self.record_process is not None:
            self.record_status_var.set('记录状态：已停止，可生成报告')

        self.root.after(200, self.update_ui)

    def on_close(self):
        running = []

        if self.record_process is not None and self.record_process.poll() is None:
            running.append('真实记录进程')

        if self.display_process is not None and self.display_process.poll() is None:
            running.append('真实机械臂实时状态与 RViz 显示')

        if running:
            confirm = messagebox.askyesno(
                '确认退出',
                '以下进程仍在运行：\n' + '\n'.join(running) + '\n\n是否停止它们并退出？'
            )

            if not confirm:
                return

        self.record_process = self.stop_process(self.record_process, '真实机械臂记录')
        self.display_process = self.stop_process(self.display_process, '真实机械臂实时状态与 RViz 显示')

        self.root.destroy()

    def run(self):
        self.root.mainloop()


def spin_ros_node(node):
    rclpy.spin(node)


def main():
    rclpy.init()

    node = NeroMonitorNode()

    ros_thread = threading.Thread(
        target=spin_ros_node,
        args=(node,),
        daemon=True
    )
    ros_thread.start()

    panel = NeroMonitorPanel(node)

    try:
        panel.run()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
