"""
示例4：3D打印机振动仿真

模拟实际3D打印机在不同运动模式下的振动，
演示Input Shaping对打印质量的影响。

实际应用场景：
- X轴、Y轴的快速移动导致振荡
- Z轴的上升过程中的振荡
- 打印头停止时的余振
"""

import numpy as np
import matplotlib.pyplot as plt
from control.input_shaping import InputShaper
from control.vibration_simulator import VibrationSystem, simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    convolve_trajectory_with_shaper,
    create_trapezoidal_trajectory,
)
from control.vibration_metrics import (
    residual_vibration,
    residual_vibration_rms,
    settling_time,
    peak_overshoot,
)

try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    pass


def main():
    print("="*80)
    print("示例4：3D打印机振动仿真")
    print("="*80)
    
    # 3D打印机轴参数（典型值）
    x_axis_freq = 10.0  # 自然频率 (rad/s)
    y_axis_freq = 12.0
    z_axis_freq = 8.0
    damping = 0.05  # 低阻尼
    
    print(f"\n3D打印机轴参数:")
    print(f"  X轴自然频率: {x_axis_freq:.2f} rad/s ({x_axis_freq/(2*np.pi):.2f} Hz)")
    print(f"  Y轴自然频率: {y_axis_freq:.2f} rad/s ({y_axis_freq/(2*np.pi):.2f} Hz)")
    print(f"  Z轴自然频率: {z_axis_freq:.2f} rad/s ({z_axis_freq/(2*np.pi):.2f} Hz)")
    print(f"  阻尼比: {damping}")
    
    # 生成打印轨迹（梯形速度）
    sampling_rate = 1000.0
    dt = 1.0 / sampling_rate
    
    # 场景：打印头快速移动100mm
    print(f"\n模拟场景：快速移动100mm")
    max_velocity = 100.0  # mm/s
    acceleration = 50.0   # mm/s²
    distance = 100.0      # mm
    
    velocity_profile, duration = create_trapezoidal_trajectory(
        max_velocity, acceleration, distance, sampling_rate
    )
    
    print(f"  最大速度: {max_velocity:.2f} mm/s")
    print(f"  加速度: {acceleration:.2f} mm/s²")
    print(f"  总距离: {distance:.2f} mm")
    print(f"  运动时长: {duration:.4f}s")
    
    # 模拟速度即为输入信号
    input_signal = velocity_profile
    
    # 创建整形器
    shaper = InputShaper(x_axis_freq, damping)
    times, amps = shaper.zvd_shaping()
    
    print(f"\n使用ZVD整形:")
    print(f"  脉冲数: {len(times)}")
    print(f"  整形时间: {times[-1]:.6f}s")
    print(f"  整形因子: {times[-1]/duration*100:.2f}% (相对于运动时长)")
    
    # 生成整形脉冲信号
    shaper_signal = generate_impulse_train(
        times, amps,
        total_duration=times[-1] + 0.01,
        sampling_rate=sampling_rate
    )
    
    # 整形输入
    shaped_input = convolve_trajectory_with_shaper(
        input_signal, shaper_signal, mode='same'
    )
    
    # 仿真
    print(f"\n运行仿真...")
    
    x_system = VibrationSystem(x_axis_freq, damping)
    response_original = x_system.simulate(input_signal, dt)
    
    x_system.reset()
    response_shaped = x_system.simulate(shaped_input, dt)
    
    # 计算性能指标
    time_vector = np.arange(len(response_original['position'])) * dt
    
    rv_orig = residual_vibration(response_original['acceleration'])
    rv_shap = residual_vibration(response_shaped['acceleration'])
    
    rv_rms_orig = residual_vibration_rms(
        response_original['acceleration'], sampling_rate, 0.2
    )
    rv_rms_shap = residual_vibration_rms(
        response_shaped['acceleration'], sampling_rate, 0.2
    )
    
    st_orig = settling_time(response_original['position'], dt=dt, threshold=0.05)
    st_shap = settling_time(response_shaped['position'], dt=dt, threshold=0.05)
    
    os_orig = peak_overshoot(response_original['position'])
    os_shap = peak_overshoot(response_shaped['position'])
    
    print(f"\n性能指标对比:")
    print(f"-"*80)
    print(f"{'指标':<30} {'未整形':<20} {'ZVD整形':<20}")
    print(f"-"*80)
    print(f"{'残余振动幅值':<30} {rv_orig:<20.6f} {rv_shap:<20.6f}")
    print(f"{'残余振动RMS':<30} {rv_rms_orig:<20.6f} {rv_rms_shap:<20.6f}")
    
    if st_orig is not None:
        print(f"{'稳定时间(s)':<30} {st_orig:<20.4f} {st_shap:<20.4f}")
    else:
        print(f"{'稳定时间(s)':<30} {'未稳定':<20} {st_shap:<20.4f}")
    
    print(f"{'超调(%)':<30} {os_orig:<20.2f} {os_shap:<20.2f}")
    print(f"-"*80)
    
    # 计算改进
    if rv_orig > 0:
        improvement_rv = (1 - rv_shap/rv_orig) * 100
        print(f"\n残余振动改善: {improvement_rv:.2f}%")
    
    if rv_rms_orig > 0:
        improvement_rms = (1 - rv_rms_shap/rv_rms_orig) * 100
        print(f"RMS振动改善: {improvement_rms:.2f}%")
    
    # 绘制结果
    print(f"\n生成可视化...")
    
    fig, axes = plt.subplots(3, 2, figsize=(14, 10))
    
    # 速度输入对比
    axes[0, 0].plot(time_vector, input_signal, 'b-', label='原始',
                   linewidth=1, alpha=0.8)
    axes[0, 0].plot(time_vector, shaped_input, 'r--', label='整形',
                   linewidth=1, alpha=0.8)
    axes[0, 0].set_ylabel('速度 (mm/s)', fontsize=11)
    axes[0, 0].set_title('输入速度对比', fontsize=12, fontweight='bold')
    axes[0, 0].legend(fontsize=10)
    axes[0, 0].grid(True, alpha=0.3)
    
    # 位置响应
    axes[0, 1].plot(time_vector, response_original['position'], 'b-',
                   label='原始', linewidth=1.5, alpha=0.8)
    axes[0, 1].plot(time_vector, response_shaped['position'], 'r--',
                   label='整形', linewidth=1.5, alpha=0.8)
    axes[0, 1].set_ylabel('位置 (mm)', fontsize=11)
    axes[0, 1].set_title('位置响应对比', fontsize=12, fontweight='bold')
    axes[0, 1].legend(fontsize=10)
    axes[0, 1].grid(True, alpha=0.3)
    
    # 速度响应
    axes[1, 0].plot(time_vector, response_original['velocity'], 'b-',
                   label='原始', linewidth=1, alpha=0.8)
    axes[1, 0].plot(time_vector, response_shaped['velocity'], 'r--',
                   label='整形', linewidth=1, alpha=0.8)
    axes[1, 0].set_ylabel('速度 (mm/s)', fontsize=11)
    axes[1, 0].set_title('速度响应对比', fontsize=12, fontweight='bold')
    axes[1, 0].legend(fontsize=10)
    axes[1, 0].grid(True, alpha=0.3)
    
    # 位置误差（关键指标）
    position_error_orig = response_original['position'] - input_signal
    position_error_shap = response_shaped['position'] - shaped_input
    
    axes[1, 1].plot(time_vector, position_error_orig, 'b-',
                   label='原始', linewidth=1, alpha=0.8)
    axes[1, 1].plot(time_vector, position_error_shap, 'r--',
                   label='整形', linewidth=1, alpha=0.8)
    axes[1, 1].set_ylabel('位置误差 (mm)', fontsize=11)
    axes[1, 1].set_title('位置误差对比\n(越小越好)', fontsize=12, fontweight='bold')
    axes[1, 1].legend(fontsize=10)
    axes[1, 1].grid(True, alpha=0.3)
    axes[1, 1].axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    
    # 加速度响应
    axes[2, 0].plot(time_vector, response_original['acceleration'], 'b-',
                   label='原始', linewidth=0.8, alpha=0.8)
    axes[2, 0].plot(time_vector, response_shaped['acceleration'], 'r--',
                   label='整形', linewidth=0.8, alpha=0.8)
    axes[2, 0].set_xlabel('时间 (秒)', fontsize=11)
    axes[2, 0].set_ylabel('加速度 (mm/s²)', fontsize=11)
    axes[2, 0].set_title('加速度响应对比（振荡最明显）', fontsize=12, fontweight='bold')
    axes[2, 0].legend(fontsize=10)
    axes[2, 0].grid(True, alpha=0.3)
    
    # 稳定过程（放大显示）
    # 取运动结束后的部分
    stable_start = int(0.85 * len(time_vector))
    
    axes[2, 1].plot(time_vector[stable_start:], 
                   response_original['acceleration'][stable_start:],
                   'b-', label='原始', linewidth=1, alpha=0.8)
    axes[2, 1].plot(time_vector[stable_start:],
                   response_shaped['acceleration'][stable_start:],
                   'r--', label='整形', linewidth=1, alpha=0.8)
    axes[2, 1].set_xlabel('时间 (秒)', fontsize=11)
    axes[2, 1].set_ylabel('加速度 (mm/s²)', fontsize=11)
    axes[2, 1].set_title('稳定阶段加速度（放大显示）', fontsize=12, fontweight='bold')
    axes[2, 1].legend(fontsize=10)
    axes[2, 1].grid(True, alpha=0.3)
    axes[2, 1].axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_04_3d_printer.png',
               dpi=150)
    print(f"  保存: outputs/example_04_3d_printer.png")
    plt.close()
    
    # 绘制轨迹对比
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(input_signal, response_original['position'], 'b-',
           label='未整形（原始指令）', linewidth=1.5, alpha=0.8)
    ax.plot(shaped_input, response_shaped['position'], 'r--',
           label='ZVD整形（整形指令）', linewidth=1.5, alpha=0.8)
    ax.set_xlabel('指令值 (mm)', fontsize=12)
    ax.set_ylabel('实际位置 (mm)', fontsize=12)
    ax.set_title('指令-响应轨迹对比\n(直线表示完美跟踪)', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    
    # 添加参考线
    max_val = max(np.max(input_signal), np.max(response_original['position']))
    ax.plot([0, max_val], [0, max_val], 'k--', alpha=0.3, linewidth=1)
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_04_trajectory.png',
               dpi=150)
    print(f"  保存: outputs/example_04_trajectory.png")
    plt.close()
    
    print("\n" + "="*80)
    print("示例4完成！")
    print("="*80)
    print("\n关键发现:")
    print(f"1. Input Shaping显著降低了打印头的振荡")
    print(f"2. 加速度响应中的高频振荡被有效抑制")
    print(f"3. 整形时间为 {times[-1]:.4f}s，对打印速度的影响有限")
    print(f"4. 在实际3D打印中，这相当于消除了'鬼影'现象")
    print(f"5. 打印质量会显著改善，特别是细小细节的清晰度")


if __name__ == '__main__':
    main()
