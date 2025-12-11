"""
快速演示：Input Shaping 算法的基本功能

这个脚本展示了如何使用 Input Shaping 库来实现振动抑制。
"""

import sys
sys.path.insert(0, '/home/engine/project')

import numpy as np
from control.input_shaping import InputShaper
from control.vibration_simulator import VibrationSystem, simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    convolve_trajectory_with_shaper,
)
from control.vibration_metrics import residual_vibration


def main():
    print("="*80)
    print("Input Shaping 振动抑制算法 - 快速演示")
    print("="*80)
    
    # 1. 系统参数
    print("\n1. 系统参数设置")
    print("-"*80)
    natural_freq = 10.0  # rad/s
    damping_ratio = 0.05
    print(f"自然频率: {natural_freq} rad/s ({natural_freq/(2*np.pi):.2f} Hz)")
    print(f"阻尼比: {damping_ratio}")
    
    # 2. 创建整形器并获取脉冲序列
    print("\n2. 整形算法对比")
    print("-"*80)
    shaper = InputShaper(natural_freq, damping_ratio)
    
    algorithms = {
        'ZV': shaper.zv_shaping(),
        'ZVD': shaper.zvd_shaping(),
        'ZVDD': shaper.zvdd_shaping(),
    }
    
    for algo_name, (times, amps) in algorithms.items():
        duration = times[-1]
        print(f"{algo_name:6s}: {len(times)}个脉冲, 整形时间={duration:.6f}s, "
              f"幅值和={sum(amps):.6f}")
    
    # 3. 生成输入信号
    print("\n3. 生成输入信号")
    print("-"*80)
    sampling_rate = 1000.0
    dt = 1.0 / sampling_rate
    duration = 1.0
    
    t_array = np.arange(int(duration * sampling_rate)) * dt
    input_signal = np.ones_like(t_array)
    
    print(f"采样率: {sampling_rate:.0f} Hz")
    print(f"信号时长: {duration:.2f}s")
    print(f"样本数: {len(input_signal)}")
    
    # 4. 应用整形（以ZVD为例）
    print("\n4. 应用ZVD整形")
    print("-"*80)
    times, amps = shaper.zvd_shaping()
    
    shaper_signal = generate_impulse_train(
        times, amps,
        total_duration=times[-1] + 0.01,
        sampling_rate=sampling_rate
    )
    
    shaped_input = convolve_trajectory_with_shaper(
        input_signal, shaper_signal, mode='same'
    )
    
    print(f"原始输入信号最大值: {np.max(input_signal):.4f}")
    print(f"整形后输入信号最大值: {np.max(shaped_input):.4f}")
    print(f"整形导致的信号延迟: {times[-1]:.6f}s")
    
    # 5. 系统仿真
    print("\n5. 系统响应仿真")
    print("-"*80)
    system = VibrationSystem(natural_freq, damping_ratio)
    
    response_original = system.simulate(input_signal, dt)
    system.reset()
    response_shaped = system.simulate(shaped_input, dt)
    
    print(f"原始系统响应: {len(response_original['position'])}样本")
    print(f"整形系统响应: {len(response_shaped['position'])}样本")
    
    # 6. 性能评估
    print("\n6. 性能指标对比")
    print("-"*80)
    
    rv_original = residual_vibration(response_original['acceleration'])
    rv_shaped = residual_vibration(response_shaped['acceleration'])
    
    reduction = (1 - rv_shaped/rv_original)*100 if rv_original > 0 else 0
    
    print(f"未整形加速度残余振动: {rv_original:.8f}")
    print(f"ZVD整形后残余振动: {rv_shaped:.8f}")
    print(f"振动抑制比: {reduction:.2f}%")
    
    # 7. 频域信息
    print("\n7. 系统频域特性")
    print("-"*80)
    params = shaper.get_parameters_info()
    print(f"自然周期: {params['natural_period']:.6f}s")
    print(f"阻尼振动频率: {params['damped_frequency']:.6f} rad/s")
    print(f"阻尼周期: {params['damped_period']:.6f}s")
    print(f"系统带宽: {params['bandwidth_hz']:.6f} Hz")
    
    # 8. 总结
    print("\n" + "="*80)
    print("演示完成！")
    print("="*80)
    print("\n关键要点:")
    print("✓ InputShaper类提供4种算法：ZV、ZVD、ZVDD、EI")
    print("✓ 不同算法在脉冲数、整形时间、容错能力之间权衡")
    print("✓ ZVD通常是最佳选择（性能和复杂度的平衡）")
    print(f"✓ 该系统可以实现 {reduction:.1f}% 的振动抑制")
    print("✓ 应用于3D打印机可以显著提高打印质量")
    
    return True


if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
