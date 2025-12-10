"""
Input Shaping 单元测试

测试内容：
1. 脉冲幅度归一化（和为1）
2. ZV条件验证：在设计频率处振动为0
3. 各整形器参数计算正确性
4. 信号整形功能
5. 振动系统仿真
6. 边界条件测试
"""

import pytest
import numpy as np
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from utils.input_shaping import (
    ShapingPulse,
    InputShapingAlgorithm,
    ZVShaper,
    ZVDShaper,
    ZVDDShaper,
    EIShaper,
    MultiModeShaper,
    create_shaper,
    create_multimode_shaper,
    calculate_shaping_parameters,
    compare_shapers,
    get_available_shapers
)
from utils.signal_shaper import (
    InputShaper,
    TrajectoryGenerator,
    shape_trajectory
)
from utils.vibration_dynamics import (
    VibrationSystem,
    MultiModeVibrationSystem,
    create_vibration_system,
    compute_vibration_metrics
)


class TestShapingPulse:
    """ShapingPulse数据类测试"""
    
    def test_pulse_creation(self):
        """测试脉冲创建"""
        pulse = ShapingPulse(time=0.01, amplitude=0.5)
        assert pulse.time == 0.01
        assert pulse.amplitude == 0.5
    
    def test_pulse_repr(self):
        """测试脉冲字符串表示"""
        pulse = ShapingPulse(time=0.01, amplitude=0.5)
        repr_str = repr(pulse)
        assert "0.01" in repr_str
        assert "0.5" in repr_str


class TestZVShaper:
    """ZV整形器测试"""
    
    def test_amplitude_sum_unity(self):
        """测试脉冲幅度和为1"""
        # 测试多种参数组合
        test_cases = [
            (30.0, 0.0),   # 无阻尼
            (30.0, 0.05),  # 典型阻尼
            (50.0, 0.1),   # 较高阻尼
            (10.0, 0.01),  # 低频低阻尼
        ]
        
        for fn, zeta in test_cases:
            shaper = ZVShaper(fn, zeta)
            amplitude_sum = sum(shaper.get_pulse_amplitudes())
            assert abs(amplitude_sum - 1.0) < 1e-10, \
                f"fn={fn}, zeta={zeta}: 幅度和={amplitude_sum}"
    
    def test_pulse_count(self):
        """测试ZV产生2个脉冲"""
        shaper = ZVShaper(30.0, 0.05)
        assert len(shaper.pulses) == 2
    
    def test_pulse_timing(self):
        """测试脉冲时间正确性"""
        fn = 30.0
        zeta = 0.05
        shaper = ZVShaper(fn, zeta)
        
        times = shaper.get_pulse_times()
        
        # 第一个脉冲在t=0
        assert times[0] == 0.0
        
        # 第二个脉冲在t=T_d/2
        T_d = shaper.T_d
        assert abs(times[1] - T_d/2) < 1e-10
    
    def test_zero_vibration_at_design_frequency(self):
        """测试在设计频率处振动为零"""
        fn = 30.0
        zeta = 0.0  # 无阻尼更容易验证
        shaper = ZVShaper(fn, zeta)
        
        # 计算在设计频率处的灵敏度
        omega = 2 * np.pi * fn
        times = shaper.get_pulse_times()
        amps = shaper.get_pulse_amplitudes()
        
        cos_sum = np.sum(amps * np.cos(omega * times))
        sin_sum = np.sum(amps * np.sin(omega * times))
        sensitivity = np.sqrt(cos_sum**2 + sin_sum**2)
        
        # 应该接近零
        assert sensitivity < 0.01, f"设计频率处灵敏度={sensitivity}"
    
    def test_invalid_frequency(self):
        """测试无效频率参数"""
        with pytest.raises(ValueError):
            ZVShaper(0, 0.05)
        
        with pytest.raises(ValueError):
            ZVShaper(-10, 0.05)
    
    def test_invalid_damping(self):
        """测试无效阻尼比参数"""
        with pytest.raises(ValueError):
            ZVShaper(30.0, -0.1)
        
        with pytest.raises(ValueError):
            ZVShaper(30.0, 1.0)


class TestZVDShaper:
    """ZVD整形器测试"""
    
    def test_amplitude_sum_unity(self):
        """测试脉冲幅度和为1"""
        test_cases = [
            (30.0, 0.0),
            (30.0, 0.05),
            (50.0, 0.1),
        ]
        
        for fn, zeta in test_cases:
            shaper = ZVDShaper(fn, zeta)
            amplitude_sum = sum(shaper.get_pulse_amplitudes())
            assert abs(amplitude_sum - 1.0) < 1e-10
    
    def test_pulse_count(self):
        """测试ZVD产生3个脉冲"""
        shaper = ZVDShaper(30.0, 0.05)
        assert len(shaper.pulses) == 3
    
    def test_pulse_timing(self):
        """测试脉冲时间间隔"""
        shaper = ZVDShaper(30.0, 0.05)
        times = shaper.get_pulse_times()
        T_d = shaper.T_d
        
        assert times[0] == 0.0
        assert abs(times[1] - T_d/2) < 1e-10
        assert abs(times[2] - T_d) < 1e-10
    
    def test_robustness_better_than_zv(self):
        """测试ZVD鲁棒性优于ZV"""
        fn = 30.0
        zeta = 0.05
        
        zv = ZVShaper(fn, zeta)
        zvd = ZVDShaper(fn, zeta)
        
        # 在频率偏移10%处比较灵敏度
        test_freq = fn * 1.1
        
        _, zv_sens = zv.get_sensitivity_curve((test_freq, test_freq), 1)
        _, zvd_sens = zvd.get_sensitivity_curve((test_freq, test_freq), 1)
        
        # ZVD的灵敏度应该更低
        assert zvd_sens[0] < zv_sens[0]


class TestZVDDShaper:
    """ZVDD整形器测试"""
    
    def test_amplitude_sum_unity(self):
        """测试脉冲幅度和为1"""
        shaper = ZVDDShaper(30.0, 0.05)
        amplitude_sum = sum(shaper.get_pulse_amplitudes())
        assert abs(amplitude_sum - 1.0) < 1e-10
    
    def test_pulse_count(self):
        """测试ZVDD产生4个脉冲"""
        shaper = ZVDDShaper(30.0, 0.05)
        assert len(shaper.pulses) == 4
    
    def test_duration_longer_than_zvd(self):
        """测试ZVDD持续时间大于ZVD"""
        fn = 30.0
        zeta = 0.05
        
        zvd = ZVDShaper(fn, zeta)
        zvdd = ZVDDShaper(fn, zeta)
        
        assert zvdd.get_total_duration() > zvd.get_total_duration()
    
    def test_highest_robustness(self):
        """测试ZVDD具有最高鲁棒性"""
        fn = 30.0
        zeta = 0.05
        
        zv = ZVShaper(fn, zeta)
        zvd = ZVDShaper(fn, zeta)
        zvdd = ZVDDShaper(fn, zeta)
        
        # 在频率偏移15%处比较
        test_freq = fn * 1.15
        
        _, zv_sens = zv.get_sensitivity_curve((test_freq, test_freq), 1)
        _, zvd_sens = zvd.get_sensitivity_curve((test_freq, test_freq), 1)
        _, zvdd_sens = zvdd.get_sensitivity_curve((test_freq, test_freq), 1)
        
        # ZVDD应该有最低的灵敏度
        assert zvdd_sens[0] < zvd_sens[0] < zv_sens[0]


class TestEIShaper:
    """EI整形器测试"""
    
    def test_amplitude_sum_unity(self):
        """测试脉冲幅度和为1"""
        shaper = EIShaper(30.0, 0.05, 0.05)
        amplitude_sum = sum(shaper.get_pulse_amplitudes())
        assert abs(amplitude_sum - 1.0) < 1e-10
    
    def test_pulse_count(self):
        """测试EI产生3个脉冲"""
        shaper = EIShaper(30.0, 0.05)
        assert len(shaper.pulses) == 3


class TestMultiModeShaper:
    """多模态整形器测试"""
    
    def test_amplitude_sum_unity(self):
        """测试组合脉冲幅度和为1"""
        shaper = MultiModeShaper([30.0, 50.0], [0.05, 0.03], 'ZV')
        amplitude_sum = sum(shaper.get_pulse_amplitudes())
        assert abs(amplitude_sum - 1.0) < 1e-10
    
    def test_pulse_count_increases(self):
        """测试多模态脉冲数增加"""
        single = ZVShaper(30.0, 0.05)
        multi = MultiModeShaper([30.0, 50.0], [0.05, 0.03], 'ZV')
        
        # 多模态的脉冲数应该更多（ZV: 2*2=4）
        assert len(multi.pulses) >= len(single.pulses)
    
    def test_suppresses_both_frequencies(self):
        """测试能同时抑制两个频率"""
        fn1, fn2 = 30.0, 50.0
        shaper = MultiModeShaper([fn1, fn2], [0.0, 0.0], 'ZV')
        
        # 检查两个频率处的灵敏度都很低
        for fn in [fn1, fn2]:
            _, sens = shaper.get_sensitivity_curve((fn, fn), 1)
            assert sens[0] < 0.1, f"频率{fn}Hz处灵敏度过高: {sens[0]}"
    
    def test_empty_frequencies_error(self):
        """测试空频率列表报错"""
        with pytest.raises(ValueError):
            MultiModeShaper([], [])
    
    def test_mismatched_lengths_error(self):
        """测试长度不匹配报错"""
        with pytest.raises(ValueError):
            MultiModeShaper([30.0, 50.0], [0.05])


class TestCreateShaper:
    """工厂函数测试"""
    
    def test_create_zv(self):
        """测试创建ZV整形器"""
        shaper = create_shaper('ZV', 30.0, 0.05)
        assert isinstance(shaper, ZVShaper)
    
    def test_create_zvd(self):
        """测试创建ZVD整形器"""
        shaper = create_shaper('ZVD', 30.0, 0.05)
        assert isinstance(shaper, ZVDShaper)
    
    def test_create_zvdd(self):
        """测试创建ZVDD整形器"""
        shaper = create_shaper('ZVDD', 30.0, 0.05)
        assert isinstance(shaper, ZVDDShaper)
    
    def test_create_case_insensitive(self):
        """测试类型名称大小写不敏感"""
        shaper1 = create_shaper('zv', 30.0)
        shaper2 = create_shaper('ZV', 30.0)
        shaper3 = create_shaper('Zv', 30.0)
        
        assert type(shaper1) == type(shaper2) == type(shaper3)
    
    def test_invalid_type_error(self):
        """测试无效类型报错"""
        with pytest.raises(ValueError):
            create_shaper('INVALID', 30.0)


class TestCalculateShapingParameters:
    """参数计算函数测试"""
    
    def test_basic_parameters(self):
        """测试基本参数计算"""
        params = calculate_shaping_parameters(30.0, 0.05)
        
        assert params['natural_frequency'] == 30.0
        assert params['damping_ratio'] == 0.05
        assert params['omega_n'] == pytest.approx(2 * np.pi * 30.0)
    
    def test_undamped_K_equals_one(self):
        """测试无阻尼时K=1"""
        params = calculate_shaping_parameters(30.0, 0.0)
        assert params['K'] == 1.0
    
    def test_damped_K_less_than_one(self):
        """测试有阻尼时K<1"""
        params = calculate_shaping_parameters(30.0, 0.05)
        assert 0 < params['K'] < 1


class TestInputShaper:
    """InputShaper类测试"""
    
    def test_initialization_with_algorithm(self):
        """测试使用算法实例初始化"""
        algorithm = ZVDShaper(30.0, 0.05)
        shaper = InputShaper(algorithm)
        assert shaper.num_pulses == 3
    
    def test_initialization_with_params(self):
        """测试使用参数初始化"""
        shaper = InputShaper(natural_frequency=30.0, damping_ratio=0.05, shaper_type='ZVD')
        assert shaper.num_pulses == 3
    
    def test_shape_trajectory_length(self):
        """测试整形后轨迹长度增加"""
        shaper = InputShaper(natural_frequency=30.0, shaper_type='ZV')
        
        time = np.linspace(0, 1, 1000)
        trajectory = np.sin(2 * np.pi * time)
        
        shaped_time, shaped_traj = shaper.shape_trajectory(time, trajectory)
        
        # 整形后长度应该增加
        assert len(shaped_traj) > len(trajectory)
    
    def test_step_command_shaping(self):
        """测试阶跃指令整形"""
        shaper = InputShaper(natural_frequency=30.0, shaper_type='ZVD')
        
        time, shaped_step = shaper.shape_step_command(1.0, dt=0.001, duration=0.1)
        
        # 整形后的阶跃应该从0开始，逐步上升到1
        assert shaped_step[0] < 1.0
        assert shaped_step[-1] == pytest.approx(1.0)
    
    def test_impulse_response(self):
        """测试脉冲响应获取"""
        shaper = InputShaper(natural_frequency=30.0, shaper_type='ZV')
        
        time, impulse = shaper.get_impulse_response(dt=0.001, duration=0.05)
        
        # 脉冲响应应该包含非零值
        assert np.max(impulse) > 0


class TestTrajectoryGenerator:
    """轨迹生成器测试"""
    
    def test_trapezoidal_velocity_endpoints(self):
        """测试梯形速度曲线端点"""
        t, pos, vel, acc = TrajectoryGenerator.generate_trapezoidal_velocity(
            distance=100, max_velocity=50, acceleration=200, dt=0.001
        )
        
        # 起点为0
        assert pos[0] == pytest.approx(0, abs=1e-6)
        # 终点为distance
        assert pos[-1] == pytest.approx(100, abs=0.1)
        # 终点速度为0
        assert vel[-1] == pytest.approx(0, abs=0.5)
    
    def test_sinusoidal_trajectory(self):
        """测试正弦轨迹生成"""
        amplitude = 10.0
        frequency = 5.0
        
        t, pos, vel, acc = TrajectoryGenerator.generate_sinusoidal_trajectory(
            amplitude=amplitude, frequency=frequency, num_cycles=2, dt=0.001
        )
        
        # 检查振幅
        assert np.max(np.abs(pos)) == pytest.approx(amplitude, rel=0.01)
    
    def test_step_trajectory(self):
        """测试阶跃轨迹生成"""
        t, pos = TrajectoryGenerator.generate_step_trajectory(
            step_amplitude=10.0, duration=1.0, step_time=0.1, dt=0.001
        )
        
        # 阶跃前为0
        idx_before = int(0.05 / 0.001)
        assert pos[idx_before] == 0.0
        
        # 阶跃后为10
        idx_after = int(0.5 / 0.001)
        assert pos[idx_after] == 10.0


class TestVibrationSystem:
    """振动系统测试"""
    
    def test_initialization(self):
        """测试系统初始化"""
        system = VibrationSystem(30.0, 0.05)
        
        assert system.natural_frequency == 30.0
        assert system.damping_ratio == 0.05
        assert system.omega_n == pytest.approx(2 * np.pi * 30.0)
    
    def test_step_response_steady_state(self):
        """测试阶跃响应稳态值"""
        system = VibrationSystem(30.0, 0.1)
        
        t, response = system.step_response(t_final=1.0)
        
        # 稳态值应该接近1
        assert response[-1] == pytest.approx(1.0, rel=0.02)
    
    def test_impulse_response_decay(self):
        """测试脉冲响应衰减"""
        system = VibrationSystem(30.0, 0.1)
        
        t, response = system.impulse_response(t_final=0.5)
        
        # 最大值应该在开始附近
        max_idx = np.argmax(np.abs(response))
        assert max_idx < len(response) // 2
        
        # 最后应该衰减接近0
        assert np.abs(response[-1]) < 0.1
    
    def test_simulate_motion(self):
        """测试运动仿真"""
        system = VibrationSystem(30.0, 0.05)
        
        dt = 0.001
        t = np.arange(0, 0.5, dt)
        input_signal = np.ones_like(t)
        
        pos, vel, acc = system.simulate_motion(t, input_signal)
        
        assert len(pos) == len(t)
        assert len(vel) == len(t)
        assert len(acc) == len(t)
    
    def test_invalid_parameters(self):
        """测试无效参数"""
        with pytest.raises(ValueError):
            VibrationSystem(0, 0.05)
        
        with pytest.raises(ValueError):
            VibrationSystem(30.0, -0.1)


class TestMultiModeVibrationSystem:
    """多模态振动系统测试"""
    
    def test_initialization(self):
        """测试初始化"""
        system = MultiModeVibrationSystem([30.0, 50.0], [0.05, 0.03])
        
        assert system.num_modes == 2
        assert len(system.single_systems) == 2
    
    def test_step_response(self):
        """测试阶跃响应"""
        system = MultiModeVibrationSystem([30.0, 50.0])
        
        t, response = system.step_response(t_final=0.5)
        
        assert len(response) == len(t)


class TestVibrationSuppression:
    """振动抑制效果综合测试"""
    
    def test_zv_reduces_vibration(self):
        """测试ZV整形减少振动"""
        fn = 30.0
        zeta = 0.05
        
        system = VibrationSystem(fn, zeta)
        shaper = InputShaper(natural_frequency=fn, damping_ratio=zeta, shaper_type='ZV')
        
        dt = 0.0001
        t = np.arange(0, 0.3, dt)
        
        # 无整形
        input_unshaped = np.ones_like(t)
        pos_unshaped, _, _ = system.simulate_motion(t, input_unshaped)
        
        # ZV整形
        _, shaped_step = shaper.shape_step_command(1.0, dt, 0.3)
        input_shaped = np.zeros_like(t)
        input_shaped[:min(len(shaped_step), len(t))] = shaped_step[:min(len(shaped_step), len(t))]
        pos_shaped, _, _ = system.simulate_motion(t, input_shaped)
        
        # 计算运动完成后的残余振动（排除初始过渡阶段）
        # 使用超调量作为振动指标
        overshoot_unshaped = np.max(pos_unshaped) - 1.0
        overshoot_shaped = np.max(pos_shaped) - 1.0
        
        # 整形后超调应该显著减少
        assert overshoot_shaped < overshoot_unshaped * 0.5
    
    def test_zvd_more_robust_than_zv(self):
        """测试ZVD比ZV更鲁棒"""
        fn_design = 30.0
        fn_actual = 33.0  # 10%偏差
        zeta = 0.05
        
        system = VibrationSystem(fn_actual, zeta)
        
        dt = 0.0001
        t = np.arange(0, 0.3, dt)
        
        # ZV整形（基于设计频率）
        shaper_zv = InputShaper(natural_frequency=fn_design, damping_ratio=zeta, shaper_type='ZV')
        _, shaped_zv = shaper_zv.shape_step_command(1.0, dt, 0.3)
        input_zv = np.zeros_like(t)
        input_zv[:min(len(shaped_zv), len(t))] = shaped_zv[:min(len(shaped_zv), len(t))]
        pos_zv, _, _ = system.simulate_motion(t, input_zv)
        
        # ZVD整形
        shaper_zvd = InputShaper(natural_frequency=fn_design, damping_ratio=zeta, shaper_type='ZVD')
        _, shaped_zvd = shaper_zvd.shape_step_command(1.0, dt, 0.3)
        input_zvd = np.zeros_like(t)
        input_zvd[:min(len(shaped_zvd), len(t))] = shaped_zvd[:min(len(shaped_zvd), len(t))]
        pos_zvd, _, _ = system.simulate_motion(t, input_zvd)
        
        # ZVD的超调应该更小（更鲁棒）
        # 当存在频率偏差时，ZVD应该表现更好
        overshoot_zv = np.max(pos_zv) - 1.0
        overshoot_zvd = np.max(pos_zvd) - 1.0
        
        # ZVD在频率偏差情况下超调更小
        assert overshoot_zvd <= overshoot_zv
    
    def test_suppression_at_resonance_frequency(self):
        """测试在共振频率处的抑制效果"""
        fn = 30.0
        zeta = 0.05
        
        system = VibrationSystem(fn, zeta)
        
        dt = 0.0001
        t = np.arange(0, 0.5, dt)
        
        # 测试各种整形器
        for shaper_type in ['ZV', 'ZVD', 'ZVDD']:
            shaper = InputShaper(natural_frequency=fn, damping_ratio=zeta, shaper_type=shaper_type)
            _, shaped_step = shaper.shape_step_command(1.0, dt, 0.5)
            input_shaped = np.zeros_like(t)
            input_shaped[:min(len(shaped_step), len(t))] = shaped_step[:min(len(shaped_step), len(t))]
            
            pos, _, _ = system.simulate_motion(t, input_shaped)
            
            # FFT分析
            residual = pos - 1.0
            n = len(residual)
            fft_result = np.fft.fft(residual)
            frequencies = np.fft.fftfreq(n, dt)
            positive_mask = frequencies > 0
            frequencies = frequencies[positive_mask]
            magnitude = np.abs(fft_result[positive_mask]) * 2 / n
            
            # 找到共振频率附近的幅度
            fn_idx = np.argmin(np.abs(frequencies - fn))
            mag_at_fn = magnitude[fn_idx]
            
            # 应该被显著抑制
            assert mag_at_fn < 0.1, f"{shaper_type}在共振频率处幅度过大: {mag_at_fn}"


class TestCompareShapers:
    """整形器比较函数测试"""
    
    def test_compare_returns_all_types(self):
        """测试比较函数返回所有类型"""
        results = compare_shapers(30.0, 0.05)
        
        assert 'ZV' in results
        assert 'ZVD' in results
        assert 'ZVDD' in results
    
    def test_compare_contains_metrics(self):
        """测试比较结果包含性能指标"""
        results = compare_shapers(30.0, 0.05)
        
        for name, data in results.items():
            assert 'num_pulses' in data
            assert 'duration' in data
            assert 'amplitude_sum' in data


class TestGetAvailableShapers:
    """可用整形器列表测试"""
    
    def test_returns_list(self):
        """测试返回列表"""
        shapers = get_available_shapers()
        assert isinstance(shapers, list)
    
    def test_contains_basic_types(self):
        """测试包含基本类型"""
        shapers = get_available_shapers()
        assert 'ZV' in shapers
        assert 'ZVD' in shapers
        assert 'ZVDD' in shapers


class TestEdgeCases:
    """边界条件测试"""
    
    def test_very_low_frequency(self):
        """测试极低频率"""
        shaper = ZVShaper(1.0, 0.05)  # 1Hz
        assert shaper.verify_amplitude_sum()
        assert shaper.get_total_duration() > 0
    
    def test_very_high_frequency(self):
        """测试极高频率"""
        shaper = ZVShaper(1000.0, 0.05)  # 1000Hz
        assert shaper.verify_amplitude_sum()
        assert shaper.get_total_duration() > 0
    
    def test_zero_damping(self):
        """测试零阻尼"""
        shaper = ZVShaper(30.0, 0.0)
        assert shaper.verify_amplitude_sum()
        
        # 零阻尼时K=1，两个脉冲幅度相等
        amps = shaper.get_pulse_amplitudes()
        assert amps[0] == pytest.approx(0.5)
        assert amps[1] == pytest.approx(0.5)
    
    def test_near_critical_damping(self):
        """测试接近临界阻尼"""
        shaper = ZVShaper(30.0, 0.99)
        assert shaper.verify_amplitude_sum()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
