"""
Input Shaping算法的单元测试。

测试内容：
1. 脉冲序列的有效性（幅值为正、和为1、时间递增）
2. 算法的数学正确性
3. 系统仿真的物理合理性
4. 信号处理功能的正确性
"""

import pytest
import numpy as np
from control.input_shaping import InputShaper, validate_impulse_sequence
from control.vibration_simulator import VibrationSystem, simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    get_system_impulse_response,
    convolve_trajectory_with_shaper,
    create_trapezoidal_trajectory,
)
from control.vibration_metrics import (
    residual_vibration,
    settling_time,
    frequency_spectrum,
)


class TestInputShaper:
    """InputShaper类的测试。"""
    
    def test_init_valid_parameters(self):
        """测试初始化有效参数。"""
        shaper = InputShaper(10.0, 0.05)
        assert shaper.omega_n == 10.0
        assert shaper.zeta == 0.05
    
    def test_init_invalid_frequency(self):
        """测试初始化无效频率。"""
        with pytest.raises(ValueError):
            InputShaper(-5.0, 0.05)
        
        with pytest.raises(ValueError):
            InputShaper(0, 0.05)
    
    def test_init_invalid_damping(self):
        """测试初始化无效阻尼比。"""
        with pytest.raises(ValueError):
            InputShaper(10.0, -0.1)
        
        with pytest.raises(ValueError):
            InputShaper(10.0, 1.5)
    
    def test_zv_shaping_pulse_count(self):
        """测试ZV算法产生2个脉冲。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zv_shaping()
        
        assert len(times) == 2
        assert len(amps) == 2
    
    def test_zv_shaping_amplitude_sum(self):
        """测试ZV脉冲幅值和为1。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zv_shaping()
        
        assert abs(sum(amps) - 1.0) < 1e-6
    
    def test_zv_shaping_positive_amplitudes(self):
        """测试ZV脉冲幅值都为正。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zv_shaping()
        
        assert all(a > 0 for a in amps)
    
    def test_zv_shaping_time_order(self):
        """测试ZV脉冲时间单调递增。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zv_shaping()
        
        assert times[0] < times[1]
        assert all(times[i] >= 0 for i in range(len(times)))
    
    def test_zvd_shaping_pulse_count(self):
        """测试ZVD算法产生3个脉冲。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zvd_shaping()
        
        assert len(times) == 3
        assert len(amps) == 3
    
    def test_zvd_shaping_amplitude_sum(self):
        """测试ZVD脉冲幅值和为1。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zvd_shaping()
        
        assert abs(sum(amps) - 1.0) < 1e-6
    
    def test_zvdd_shaping_pulse_count(self):
        """测试ZVDD算法产生4个脉冲。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zvdd_shaping()
        
        assert len(times) == 4
        assert len(amps) == 4
    
    def test_zvdd_shaping_amplitude_sum(self):
        """测试ZVDD脉冲幅值和为1。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zvdd_shaping()
        
        assert abs(sum(amps) - 1.0) < 1e-6
    
    def test_get_impulse_sequence_zv(self):
        """测试通用接口获取ZV序列。"""
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.get_impulse_sequence('zv')
        
        assert len(times) == 2
        assert abs(sum(amps) - 1.0) < 1e-6
    
    def test_get_impulse_sequence_invalid(self):
        """测试无效的算法名。"""
        shaper = InputShaper(10.0, 0.05)
        
        with pytest.raises(ValueError):
            shaper.get_impulse_sequence('invalid_algo')
    
    def test_shaping_duration(self):
        """测试获取整形时间。"""
        shaper = InputShaper(10.0, 0.05)
        
        duration_zv = shaper.get_shaping_duration('zv')
        duration_zvd = shaper.get_shaping_duration('zvd')
        duration_zvdd = shaper.get_shaping_duration('zvdd')
        
        # 脉冲越多，整形时间越长
        assert duration_zv < duration_zvd < duration_zvdd
    
    def test_parameters_info(self):
        """测试参数信息获取。"""
        shaper = InputShaper(10.0, 0.05)
        params = shaper.get_parameters_info()
        
        assert 'natural_frequency' in params
        assert 'damping_ratio' in params
        assert 'natural_period' in params
        assert params['natural_frequency'] == 10.0
        assert params['damping_ratio'] == 0.05
    
    def test_critical_damping(self):
        """测试临界阻尼情况。"""
        shaper = InputShaper(10.0, 1.0)  # 临界阻尼
        times, amps = shaper.zv_shaping()
        
        # 临界阻尼时返回单脉冲
        assert len(times) == 1
        assert amps[0] == 1.0
    
    def test_frequency_consistency(self):
        """测试不同频率的一致性。"""
        freqs = [5.0, 10.0, 20.0, 50.0]
        
        for freq in freqs:
            shaper = InputShaper(freq, 0.05)
            times, amps = shaper.zvd_shaping()
            
            # 验证脉冲幅值和
            assert abs(sum(amps) - 1.0) < 1e-6
            
            # 验证脉冲时间非负
            assert all(t >= 0 for t in times)


class TestImpulseSequenceValidation:
    """脉冲序列验证函数的测试。"""
    
    def test_valid_sequence(self):
        """测试有效序列。"""
        times = [0, 0.1]
        amps = [0.6, 0.4]
        
        assert validate_impulse_sequence(times, amps) is True
    
    def test_invalid_amplitude_sum(self):
        """测试幅值和不为1的序列。"""
        times = [0, 0.1]
        amps = [0.5, 0.4]  # 和为0.9
        
        assert validate_impulse_sequence(times, amps) is False
    
    def test_negative_amplitude(self):
        """测试含有负幅值的序列。"""
        times = [0, 0.1]
        amps = [0.6, -0.4]
        
        assert validate_impulse_sequence(times, amps) is False
    
    def test_non_increasing_time(self):
        """测试时间不递增的序列。"""
        times = [0.1, 0.05]
        amps = [0.6, 0.4]
        
        assert validate_impulse_sequence(times, amps) is False
    
    def test_empty_sequence(self):
        """测试空序列。"""
        times = []
        amps = []
        
        assert validate_impulse_sequence(times, amps) is False


class TestVibrationSystem:
    """振动系统仿真的测试。"""
    
    def test_init_valid_parameters(self):
        """测试初始化有效参数。"""
        system = VibrationSystem(10.0, 0.05)
        assert system.omega_n == 10.0
        assert system.zeta == 0.05
    
    def test_simulate_step(self):
        """测试单步仿真。"""
        system = VibrationSystem(10.0, 0.05)
        
        # 施加单位脉冲
        pos, vel = system.simulate_step(1.0, 0.001)
        
        # 位置应该改变（因为有速度）
        assert pos != 0 or vel != 0
    
    def test_simulate_full(self):
        """测试完整仿真。"""
        system = VibrationSystem(10.0, 0.05)
        
        # 恒定输入
        input_force = np.ones(100)
        response = system.simulate(input_force, 0.001)
        
        assert 'position' in response
        assert 'velocity' in response
        assert 'acceleration' in response
        assert 'time' in response
        
        assert len(response['position']) == 100
        assert len(response['velocity']) == 100
        assert len(response['acceleration']) == 100
    
    def test_energy_conservation(self):
        """测试能量守恒（近似）。"""
        system = VibrationSystem(10.0, 0.05)
        
        # 阶跃输入
        input_force = np.ones(1000)
        response = system.simulate(input_force, 0.001)
        
        # 系统应该收敛到平衡位置
        # 最后的位置应该接近稳定值
        final_pos = response['position'][-100:]
        final_vel = response['velocity'][-100:]
        
        # 最终速度应该接近0
        assert np.mean(np.abs(final_vel)) < 0.1
    
    def test_reset(self):
        """测试状态重置。"""
        system = VibrationSystem(10.0, 0.05)
        
        # 运行仿真
        input_force = np.ones(100)
        system.simulate(input_force, 0.001)
        
        # 检查状态不为0
        assert np.any(system.state != 0)
        
        # 重置
        system.reset()
        
        # 状态应该为0
        assert np.all(system.state == 0)


class TestSignalProcessing:
    """信号处理功能的测试。"""
    
    def test_generate_impulse_train(self):
        """测试脉冲列生成。"""
        times = [0, 0.1]
        amps = [0.6, 0.4]
        
        signal = generate_impulse_train(times, amps, 0.2, 1000)
        
        assert len(signal) == 200
        assert np.sum(signal) > 0
    
    def test_impulse_response(self):
        """测试系统脉冲响应。"""
        h = get_system_impulse_response(10.0, 0.05, 1.0, 1000)
        
        assert len(h) == 1000
        # 脉冲响应应该是振荡衰减的
        # 初始值应该接近0（因为sin(0)=0）
        assert np.abs(h[0]) < 1e-6
        # 检查衰减特性：后面的值的绝对值应该小于前面的
        assert np.abs(h[-1]) < np.abs(h[500])  # 衰减
    
    def test_convolve_trajectory(self):
        """测试轨迹卷积。"""
        traj = np.ones(100)
        shaper = np.array([0.6, 0.4])
        
        result = convolve_trajectory_with_shaper(traj, shaper, mode='same')
        
        assert len(result) == len(traj)
    
    def test_trapezoidal_trajectory(self):
        """测试梯形轨迹生成。"""
        v_profile, duration = create_trapezoidal_trajectory(
            max_velocity=10.0,
            acceleration=5.0,
            distance=100.0,
            sampling_rate=1000.0
        )
        
        # 最大速度不应超过指定值
        assert np.max(v_profile) <= 10.0 * 1.01  # 允许1%误差
        
        # 速度应该非负
        assert np.all(v_profile >= 0)
        
        # 时长应该合理
        assert duration > 0


class TestVibrationMetrics:
    """振动指标的测试。"""
    
    def test_residual_vibration(self):
        """测试残余振动计算。"""
        # 在脉冲刚开始时有振荡，然后逐渐衰减
        t = np.linspace(0, 10, 1000)
        # 衰减振荡：振幅随时间衰减
        signal = np.exp(-t/5) * np.sin(10 * t)
        
        rv = residual_vibration(signal)
        
        # 残余振动应该是最后部分的振幅范围
        assert rv >= 0
        # 由于信号在衰减，残余振动应该相对较小
        assert rv < 0.5
    
    def test_frequency_spectrum(self):
        """测试频谱计算。"""
        # 单频正弦波
        t = np.linspace(0, 1, 1000)
        freq_target = 10.0  # Hz
        signal = np.sin(2 * np.pi * freq_target * t)
        
        freqs, mag = frequency_spectrum(signal, sampling_rate=1000.0)
        
        # 找到主导频率
        idx = np.argmax(mag)
        freq_found = freqs[idx]
        
        # 应该接近目标频率
        assert abs(freq_found - freq_target) < 1.0


class TestIntegration:
    """整体集成测试。"""
    
    def test_complete_workflow(self):
        """测试完整的整形工作流。"""
        # 1. 创建整形器
        shaper = InputShaper(10.0, 0.05)
        times, amps = shaper.zvd_shaping()
        
        # 2. 验证脉冲序列
        assert validate_impulse_sequence(times, amps)
        
        # 3. 生成输入信号
        input_signal = np.ones(1000)
        
        # 4. 生成整形脉冲
        shaper_signal = generate_impulse_train(
            times, amps, times[-1] + 0.01, 1000.0
        )
        
        # 5. 整形输入
        shaped_input = convolve_trajectory_with_shaper(
            input_signal, shaper_signal, mode='same'
        )
        
        # 6. 仿真系统
        system = VibrationSystem(10.0, 0.05)
        response_original = system.simulate(input_signal, 0.001)
        system.reset()
        response_shaped = system.simulate(shaped_input, 0.001)
        
        # 7. 计算指标
        rv_orig = residual_vibration(response_original['acceleration'])
        rv_shap = residual_vibration(response_shaped['acceleration'])
        
        # 整形应该降低振动
        assert rv_shap < rv_orig
    
    def test_compare_algorithms(self):
        """测试多个算法的对比。"""
        shaper = InputShaper(10.0, 0.05)
        
        # 获取不同算法的脉冲序列
        zv_times, zv_amps = shaper.zv_shaping()
        zvd_times, zvd_amps = shaper.zvd_shaping()
        zvdd_times, zvdd_amps = shaper.zvdd_shaping()
        
        # 验证都有效
        assert validate_impulse_sequence(zv_times, zv_amps)
        assert validate_impulse_sequence(zvd_times, zvd_amps)
        assert validate_impulse_sequence(zvdd_times, zvdd_amps)
        
        # 验证脉冲数
        assert len(zv_times) == 2
        assert len(zvd_times) == 3
        assert len(zvdd_times) == 4


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
