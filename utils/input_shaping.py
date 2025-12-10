"""
Input Shaping 核心算法模块

本模块实现多种经典的Input Shaping算法，用于3D打印机等精密运动系统的振动控制。
Input Shaping通过修改步进电机的脉冲信号（前馈控制），主动抵消机械系统的残余振动。

算法原理：
- 将一个输入脉冲分解为多个较小的脉冲
- 脉冲的时间和幅度经过精确计算，使得振动在指定频率处相互抵消
- 不同的Shaping方法对参数不确定性有不同的鲁棒性

支持的算法：
1. ZV (Zero Vibration): 最简单，对频率敏感
2. ZVD (Zero Vibration Derivative): 对频率偏差更鲁棒
3. ZVDD (Zero Vibration Derivative Derivative): 最高鲁棒性
4. Multi-mode Shaping: 同时处理多个共振频率

参考文献：
- N.C. Singer, W.P. Seering, "Preshaping Command Inputs to Reduce System Vibration"
- W.E. Singhose, "Command Generation for Flexible Systems"
"""

import numpy as np
from typing import List, Tuple, Optional, Dict, Union
from dataclasses import dataclass


@dataclass
class ShapingPulse:
    """
    单个整形脉冲的数据结构
    
    属性:
        time: 脉冲发生时间 (秒)
        amplitude: 脉冲幅度 (归一化，总和为1)
    """
    time: float
    amplitude: float
    
    def __repr__(self) -> str:
        """返回脉冲的字符串表示"""
        return f"ShapingPulse(t={self.time:.6f}s, A={self.amplitude:.6f})"


class InputShapingAlgorithm:
    """
    Input Shaping算法基类
    
    提供所有Input Shaping算法的公共接口和辅助方法。
    
    属性:
        natural_frequency: 系统固有频率 (Hz)
        damping_ratio: 阻尼比 (无量纲，0 < zeta < 1 为欠阻尼)
        pulses: 计算得到的脉冲序列
    """
    
    def __init__(self, natural_frequency: float, damping_ratio: float = 0.0):
        """
        初始化Input Shaping算法
        
        参数:
            natural_frequency: 系统固有频率 (Hz)，必须大于0
            damping_ratio: 阻尼比 (默认0，无阻尼)，范围 [0, 1)
            
        异常:
            ValueError: 参数超出有效范围时抛出
        """
        # 参数验证
        if natural_frequency <= 0:
            raise ValueError(f"固有频率必须大于0，当前值: {natural_frequency}")
        if damping_ratio < 0 or damping_ratio >= 1:
            raise ValueError(f"阻尼比必须在 [0, 1) 范围内，当前值: {damping_ratio}")
        
        self.natural_frequency = natural_frequency
        self.damping_ratio = damping_ratio
        self.pulses: List[ShapingPulse] = []
        
        # 计算派生参数
        self._calculate_derived_params()
        # 计算脉冲序列（由子类实现）
        self._calculate_pulses()
    
    def _calculate_derived_params(self) -> None:
        """
        计算派生参数
        
        根据固有频率和阻尼比计算：
        - omega_n: 无阻尼固有角频率 (rad/s)
        - omega_d: 阻尼固有角频率 (rad/s)
        - K: 指数衰减因子
        - T_d: 阻尼振动周期 (s)
        """
        # 无阻尼固有角频率
        self.omega_n = 2 * np.pi * self.natural_frequency
        
        # 阻尼固有角频率（考虑阻尼的影响）
        # omega_d = omega_n * sqrt(1 - zeta^2)
        self.omega_d = self.omega_n * np.sqrt(1 - self.damping_ratio**2)
        
        # 阻尼振动周期
        if self.omega_d > 0:
            self.T_d = 2 * np.pi / self.omega_d
        else:
            self.T_d = float('inf')
        
        # 指数衰减因子 K = exp(-zeta * pi / sqrt(1 - zeta^2))
        if self.damping_ratio < 1 and self.damping_ratio > 0:
            sqrt_term = np.sqrt(1 - self.damping_ratio**2)
            self.K = np.exp(-np.pi * self.damping_ratio / sqrt_term)
        elif self.damping_ratio == 0:
            # 无阻尼情况
            self.K = 1.0
        else:
            self.K = 0.0
    
    def _calculate_pulses(self) -> None:
        """
        计算脉冲序列（由子类实现）
        
        子类必须重写此方法，根据具体算法计算脉冲时间和幅度。
        """
        raise NotImplementedError("子类必须实现 _calculate_pulses 方法")
    
    def get_pulses(self) -> List[ShapingPulse]:
        """
        获取脉冲序列
        
        返回:
            ShapingPulse对象列表，按时间排序
        """
        return self.pulses.copy()
    
    def get_pulse_times(self) -> np.ndarray:
        """
        获取脉冲时间数组
        
        返回:
            numpy数组，包含所有脉冲的发生时间
        """
        return np.array([p.time for p in self.pulses])
    
    def get_pulse_amplitudes(self) -> np.ndarray:
        """
        获取脉冲幅度数组
        
        返回:
            numpy数组，包含所有脉冲的幅度（归一化，总和为1）
        """
        return np.array([p.amplitude for p in self.pulses])
    
    def get_total_duration(self) -> float:
        """
        获取整形器的总持续时间
        
        返回:
            从第一个脉冲到最后一个脉冲的时间间隔（秒）
        """
        if not self.pulses:
            return 0.0
        return self.pulses[-1].time - self.pulses[0].time
    
    def verify_amplitude_sum(self, tolerance: float = 1e-10) -> bool:
        """
        验证脉冲幅度之和是否为1
        
        参数:
            tolerance: 允许的误差容限
            
        返回:
            True 如果幅度和在容限内等于1
        """
        amplitude_sum = sum(p.amplitude for p in self.pulses)
        return abs(amplitude_sum - 1.0) < tolerance
    
    def get_sensitivity_curve(
        self, 
        freq_range: Optional[Tuple[float, float]] = None,
        num_points: int = 200
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算残余振动灵敏度曲线
        
        评估整形器对不同输入频率的残余振动抑制效果。
        
        参数:
            freq_range: 频率范围 (f_min, f_max)，默认为 (0.5*fn, 1.5*fn)
            num_points: 采样点数
            
        返回:
            (frequencies, sensitivity): 频率数组和对应的灵敏度值
        """
        # 默认频率范围
        if freq_range is None:
            freq_range = (0.5 * self.natural_frequency, 1.5 * self.natural_frequency)
        
        frequencies = np.linspace(freq_range[0], freq_range[1], num_points)
        sensitivity = np.zeros(num_points)
        
        times = self.get_pulse_times()
        amplitudes = self.get_pulse_amplitudes()
        
        for i, freq in enumerate(frequencies):
            omega = 2 * np.pi * freq
            
            # 计算残余振动幅度
            # V(omega) = sqrt((sum(Ai*cos(omega*ti)))^2 + (sum(Ai*sin(omega*ti)))^2)
            cos_sum = np.sum(amplitudes * np.cos(omega * times))
            sin_sum = np.sum(amplitudes * np.sin(omega * times))
            
            sensitivity[i] = np.sqrt(cos_sum**2 + sin_sum**2)
        
        return frequencies, sensitivity
    
    def __repr__(self) -> str:
        """返回算法的字符串表示"""
        return (f"{self.__class__.__name__}("
                f"fn={self.natural_frequency:.2f}Hz, "
                f"zeta={self.damping_ratio:.4f}, "
                f"pulses={len(self.pulses)})")


class ZVShaper(InputShapingAlgorithm):
    """
    ZV (Zero Vibration) 整形器
    
    最基础的Input Shaping算法，使用2个脉冲实现振动抵消。
    
    原理：
    - 将输入脉冲分为两个，第二个脉冲延迟半个阻尼周期
    - 两个脉冲产生的振动正好相位相反，相互抵消
    
    优点：
    - 响应时间最短（仅延迟T_d/2）
    - 实现简单
    
    缺点：
    - 对频率偏差敏感
    - 需要精确的系统模型
    
    数学公式：
        K = exp(-zeta * pi / sqrt(1 - zeta^2))
        A1 = 1 / (1 + K)
        A2 = K / (1 + K)
        t1 = 0
        t2 = T_d / 2
    """
    
    def _calculate_pulses(self) -> None:
        """
        计算ZV整形器的脉冲参数
        
        ZV使用2个脉冲：
        - 第一个脉冲在t=0，幅度为 1/(1+K)
        - 第二个脉冲在t=T_d/2，幅度为 K/(1+K)
        """
        K = self.K
        
        # 计算脉冲幅度
        A1 = 1.0 / (1.0 + K)
        A2 = K / (1.0 + K)
        
        # 计算脉冲时间
        t1 = 0.0
        t2 = self.T_d / 2.0
        
        # 创建脉冲序列
        self.pulses = [
            ShapingPulse(time=t1, amplitude=A1),
            ShapingPulse(time=t2, amplitude=A2)
        ]


class ZVDShaper(InputShapingAlgorithm):
    """
    ZVD (Zero Vibration Derivative) 整形器
    
    改进的Input Shaping算法，使用3个脉冲，对频率偏差更鲁棒。
    
    原理：
    - 在ZV的基础上增加一个约束条件
    - 不仅使残余振动为零，还使其对频率的导数为零
    - 这样在设计频率附近，振动抑制效果对频率变化不敏感
    
    优点：
    - 对±10%的频率偏差仍有较好的抑制效果
    - 适合参数不确定的实际系统
    
    缺点：
    - 响应时间比ZV长（延迟T_d）
    
    数学公式：
        A1 = 1 / (1 + 2K + K^2)
        A2 = 2K / (1 + 2K + K^2)
        A3 = K^2 / (1 + 2K + K^2)
        t1 = 0, t2 = T_d/2, t3 = T_d
    """
    
    def _calculate_pulses(self) -> None:
        """
        计算ZVD整形器的脉冲参数
        
        ZVD使用3个脉冲，间隔为T_d/2：
        - 脉冲幅度比例为 1 : 2K : K^2
        - 归一化后总和为1
        """
        K = self.K
        K2 = K * K
        
        # 分母: (1 + K)^2 = 1 + 2K + K^2
        denominator = 1.0 + 2.0 * K + K2
        
        # 计算脉冲幅度
        A1 = 1.0 / denominator
        A2 = 2.0 * K / denominator
        A3 = K2 / denominator
        
        # 计算脉冲时间
        t1 = 0.0
        t2 = self.T_d / 2.0
        t3 = self.T_d
        
        # 创建脉冲序列
        self.pulses = [
            ShapingPulse(time=t1, amplitude=A1),
            ShapingPulse(time=t2, amplitude=A2),
            ShapingPulse(time=t3, amplitude=A3)
        ]


class ZVDDShaper(InputShapingAlgorithm):
    """
    ZVDD (Zero Vibration Derivative Derivative) 整形器
    
    高鲁棒性Input Shaping算法，使用4个脉冲。
    
    原理：
    - 在ZVD的基础上再增加一个约束条件
    - 使残余振动、一阶导数和二阶导数都为零
    - 提供最高的参数鲁棒性
    
    优点：
    - 对±20%的频率偏差仍有良好的抑制效果
    - 适合参数高度不确定的系统
    
    缺点：
    - 响应时间最长（延迟1.5*T_d）
    - 脉冲幅度分布更分散
    
    数学公式：
        A1 = 1 / (1 + 3K + 3K^2 + K^3)
        A2 = 3K / (1 + 3K + 3K^2 + K^3)
        A3 = 3K^2 / (1 + 3K + 3K^2 + K^3)
        A4 = K^3 / (1 + 3K + 3K^2 + K^3)
        t_i = (i-1) * T_d / 2, i = 1,2,3,4
    """
    
    def _calculate_pulses(self) -> None:
        """
        计算ZVDD整形器的脉冲参数
        
        ZVDD使用4个脉冲，间隔为T_d/2：
        - 脉冲幅度比例为 1 : 3K : 3K^2 : K^3 (二项式展开系数)
        - 归一化后总和为1
        """
        K = self.K
        K2 = K * K
        K3 = K * K * K
        
        # 分母: (1 + K)^3 = 1 + 3K + 3K^2 + K^3
        denominator = 1.0 + 3.0 * K + 3.0 * K2 + K3
        
        # 计算脉冲幅度（二项式系数: C(3,0), C(3,1), C(3,2), C(3,3)）
        A1 = 1.0 / denominator
        A2 = 3.0 * K / denominator
        A3 = 3.0 * K2 / denominator
        A4 = K3 / denominator
        
        # 计算脉冲时间
        t1 = 0.0
        t2 = self.T_d / 2.0
        t3 = self.T_d
        t4 = 1.5 * self.T_d
        
        # 创建脉冲序列
        self.pulses = [
            ShapingPulse(time=t1, amplitude=A1),
            ShapingPulse(time=t2, amplitude=A2),
            ShapingPulse(time=t3, amplitude=A3),
            ShapingPulse(time=t4, amplitude=A4)
        ]


class EIShaper(InputShapingAlgorithm):
    """
    EI (Extra-Insensitive) 整形器
    
    另一种高鲁棒性设计，允许在设计频率处保留少量残余振动。
    
    原理：
    - 放宽ZV的零振动约束，允许一定的残余振动（通常5%）
    - 换取对频率偏差的更高容忍度
    
    参数:
        vibration_tolerance: 允许的残余振动百分比（默认5%）
    """
    
    def __init__(
        self, 
        natural_frequency: float, 
        damping_ratio: float = 0.0,
        vibration_tolerance: float = 0.05
    ):
        """
        初始化EI整形器
        
        参数:
            natural_frequency: 系统固有频率 (Hz)
            damping_ratio: 阻尼比
            vibration_tolerance: 允许的残余振动百分比（0~1）
        """
        self.vibration_tolerance = vibration_tolerance
        super().__init__(natural_frequency, damping_ratio)
    
    def _calculate_pulses(self) -> None:
        """
        计算EI整形器的脉冲参数
        
        EI使用3个脉冲，但幅度计算考虑了残余振动容限。
        """
        V = self.vibration_tolerance
        K = self.K
        
        # EI整形器的系数计算（简化版本）
        # 实际计算较复杂，这里使用近似公式
        
        if self.damping_ratio == 0:
            # 无阻尼情况的简化公式
            A1 = (1.0 + V) / 4.0
            A2 = (1.0 - V) / 2.0
            A3 = (1.0 + V) / 4.0
            
            # 对于无阻尼，调整时间
            t1 = 0.0
            t2 = self.T_d / 2.0
            t3 = self.T_d
        else:
            # 有阻尼情况使用ZVD作为基础，略微调整
            K2 = K * K
            denominator = 1.0 + 2.0 * K + K2
            
            # 基于ZVD的近似
            A1 = (1.0 + V * denominator) / (denominator * (1.0 + V))
            A2 = 2.0 * K / denominator
            A3 = K2 * (1.0 + V * denominator) / (denominator * (1.0 + V))
            
            # 重新归一化
            total = A1 + A2 + A3
            A1 /= total
            A2 /= total
            A3 /= total
            
            t1 = 0.0
            t2 = self.T_d / 2.0
            t3 = self.T_d
        
        self.pulses = [
            ShapingPulse(time=t1, amplitude=A1),
            ShapingPulse(time=t2, amplitude=A2),
            ShapingPulse(time=t3, amplitude=A3)
        ]


class MultiModeShaper:
    """
    多模态整形器
    
    用于同时抑制多个共振频率的振动，适用于复杂机械系统。
    
    原理：
    - 将多个单频率整形器的脉冲序列进行卷积
    - 结果是一个能同时抑制所有目标频率的组合整形器
    
    示例：
        # 创建抑制两个频率的整形器
        shaper = MultiModeShaper(
            frequencies=[30.0, 50.0],  # Hz
            damping_ratios=[0.05, 0.03],
            shaper_type='ZVD'
        )
    """
    
    def __init__(
        self,
        frequencies: List[float],
        damping_ratios: Optional[List[float]] = None,
        shaper_type: str = 'ZV'
    ):
        """
        初始化多模态整形器
        
        参数:
            frequencies: 需要抑制的频率列表 (Hz)
            damping_ratios: 各频率对应的阻尼比列表，默认全为0
            shaper_type: 使用的基础整形器类型 ('ZV', 'ZVD', 'ZVDD')
            
        异常:
            ValueError: 参数无效时抛出
        """
        if not frequencies:
            raise ValueError("频率列表不能为空")
        
        self.frequencies = list(frequencies)
        self.num_modes = len(frequencies)
        
        # 处理阻尼比
        if damping_ratios is None:
            self.damping_ratios = [0.0] * self.num_modes
        else:
            if len(damping_ratios) != self.num_modes:
                raise ValueError("阻尼比列表长度必须与频率列表相同")
            self.damping_ratios = list(damping_ratios)
        
        # 选择基础整形器类型
        self.shaper_type = shaper_type.upper()
        shaper_classes = {
            'ZV': ZVShaper,
            'ZVD': ZVDShaper,
            'ZVDD': ZVDDShaper
        }
        
        if self.shaper_type not in shaper_classes:
            raise ValueError(f"不支持的整形器类型: {shaper_type}")
        
        self.shaper_class = shaper_classes[self.shaper_type]
        
        # 创建各单模态整形器
        self.single_shapers: List[InputShapingAlgorithm] = []
        for freq, zeta in zip(self.frequencies, self.damping_ratios):
            shaper = self.shaper_class(freq, zeta)
            self.single_shapers.append(shaper)
        
        # 计算组合脉冲序列
        self.pulses: List[ShapingPulse] = []
        self._calculate_combined_pulses()
    
    def _calculate_combined_pulses(self) -> None:
        """
        计算组合脉冲序列
        
        通过卷积合并多个单模态整形器的脉冲序列。
        卷积在脉冲整形中相当于将一个整形器的每个脉冲
        替换为另一个整形器的完整脉冲序列（幅度按比例缩放）。
        """
        # 从第一个整形器开始
        current_times = self.single_shapers[0].get_pulse_times()
        current_amps = self.single_shapers[0].get_pulse_amplitudes()
        
        # 逐个卷积后续整形器
        for shaper in self.single_shapers[1:]:
            new_times = []
            new_amps = []
            
            shaper_times = shaper.get_pulse_times()
            shaper_amps = shaper.get_pulse_amplitudes()
            
            # 对当前序列中的每个脉冲
            for t1, a1 in zip(current_times, current_amps):
                # 与新整形器的每个脉冲组合
                for t2, a2 in zip(shaper_times, shaper_amps):
                    new_times.append(t1 + t2)
                    new_amps.append(a1 * a2)
            
            # 合并相同时间的脉冲
            current_times, current_amps = self._merge_pulses(
                np.array(new_times), 
                np.array(new_amps)
            )
        
        # 创建最终脉冲序列
        self.pulses = [
            ShapingPulse(time=t, amplitude=a) 
            for t, a in zip(current_times, current_amps)
        ]
    
    def _merge_pulses(
        self, 
        times: np.ndarray, 
        amps: np.ndarray, 
        tolerance: float = 1e-10
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        合并时间相近的脉冲
        
        参数:
            times: 脉冲时间数组
            amps: 脉冲幅度数组
            tolerance: 时间容限，小于此值的时间差视为相同时间
            
        返回:
            合并后的 (times, amplitudes) 元组
        """
        if len(times) == 0:
            return times, amps
        
        # 按时间排序
        sort_idx = np.argsort(times)
        times = times[sort_idx]
        amps = amps[sort_idx]
        
        merged_times = [times[0]]
        merged_amps = [amps[0]]
        
        for t, a in zip(times[1:], amps[1:]):
            if abs(t - merged_times[-1]) < tolerance:
                # 合并到上一个脉冲
                merged_amps[-1] += a
            else:
                # 新脉冲
                merged_times.append(t)
                merged_amps.append(a)
        
        return np.array(merged_times), np.array(merged_amps)
    
    def get_pulses(self) -> List[ShapingPulse]:
        """获取组合脉冲序列"""
        return self.pulses.copy()
    
    def get_pulse_times(self) -> np.ndarray:
        """获取脉冲时间数组"""
        return np.array([p.time for p in self.pulses])
    
    def get_pulse_amplitudes(self) -> np.ndarray:
        """获取脉冲幅度数组"""
        return np.array([p.amplitude for p in self.pulses])
    
    def get_total_duration(self) -> float:
        """获取整形器的总持续时间"""
        if not self.pulses:
            return 0.0
        return self.pulses[-1].time - self.pulses[0].time
    
    def get_sensitivity_curve(
        self, 
        freq_range: Optional[Tuple[float, float]] = None,
        num_points: int = 200
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算残余振动灵敏度曲线
        
        参数:
            freq_range: 频率范围，默认覆盖所有目标频率
            num_points: 采样点数
            
        返回:
            (frequencies, sensitivity): 频率数组和灵敏度值
        """
        # 默认频率范围：覆盖所有目标频率的0.5到1.5倍
        if freq_range is None:
            f_min = min(self.frequencies) * 0.5
            f_max = max(self.frequencies) * 1.5
            freq_range = (f_min, f_max)
        
        frequencies = np.linspace(freq_range[0], freq_range[1], num_points)
        sensitivity = np.zeros(num_points)
        
        times = self.get_pulse_times()
        amplitudes = self.get_pulse_amplitudes()
        
        for i, freq in enumerate(frequencies):
            omega = 2 * np.pi * freq
            cos_sum = np.sum(amplitudes * np.cos(omega * times))
            sin_sum = np.sum(amplitudes * np.sin(omega * times))
            sensitivity[i] = np.sqrt(cos_sum**2 + sin_sum**2)
        
        return frequencies, sensitivity
    
    def __repr__(self) -> str:
        """返回整形器的字符串表示"""
        freq_str = ", ".join([f"{f:.1f}Hz" for f in self.frequencies])
        return (f"MultiModeShaper(type={self.shaper_type}, "
                f"frequencies=[{freq_str}], "
                f"pulses={len(self.pulses)})")


# ============================================================================
# 便捷工厂函数
# ============================================================================

def create_shaper(
    shaper_type: str,
    natural_frequency: float,
    damping_ratio: float = 0.0,
    **kwargs
) -> Union[InputShapingAlgorithm, MultiModeShaper]:
    """
    创建整形器的工厂函数
    
    参数:
        shaper_type: 整形器类型 ('ZV', 'ZVD', 'ZVDD', 'EI')
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        **kwargs: 其他参数（如EI的vibration_tolerance）
        
    返回:
        对应类型的整形器实例
        
    示例:
        >>> shaper = create_shaper('ZVD', 30.0, 0.05)
        >>> print(shaper.get_pulses())
    """
    shaper_type = shaper_type.upper()
    
    shapers = {
        'ZV': ZVShaper,
        'ZVD': ZVDShaper,
        'ZVDD': ZVDDShaper,
        'EI': EIShaper
    }
    
    if shaper_type not in shapers:
        raise ValueError(f"不支持的整形器类型: {shaper_type}。"
                        f"支持的类型: {list(shapers.keys())}")
    
    return shapers[shaper_type](natural_frequency, damping_ratio, **kwargs)


def create_multimode_shaper(
    frequencies: List[float],
    damping_ratios: Optional[List[float]] = None,
    shaper_type: str = 'ZV'
) -> MultiModeShaper:
    """
    创建多模态整形器的工厂函数
    
    参数:
        frequencies: 需要抑制的频率列表 (Hz)
        damping_ratios: 阻尼比列表
        shaper_type: 基础整形器类型
        
    返回:
        MultiModeShaper实例
        
    示例:
        >>> shaper = create_multimode_shaper([30.0, 50.0], [0.05, 0.03], 'ZVD')
    """
    return MultiModeShaper(frequencies, damping_ratios, shaper_type)


def calculate_shaping_parameters(
    natural_frequency: float,
    damping_ratio: float = 0.0
) -> Dict[str, float]:
    """
    计算Input Shaping的基本参数
    
    用于诊断和调试，返回所有相关的计算参数。
    
    参数:
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        
    返回:
        包含所有计算参数的字典
        
    示例:
        >>> params = calculate_shaping_parameters(30.0, 0.05)
        >>> print(f"阻尼周期: {params['T_d']:.4f}s")
    """
    omega_n = 2 * np.pi * natural_frequency
    sqrt_term = np.sqrt(1 - damping_ratio**2)
    omega_d = omega_n * sqrt_term
    T_d = 2 * np.pi / omega_d if omega_d > 0 else float('inf')
    
    if damping_ratio > 0:
        K = np.exp(-np.pi * damping_ratio / sqrt_term)
    else:
        K = 1.0
    
    return {
        'natural_frequency': natural_frequency,
        'damping_ratio': damping_ratio,
        'omega_n': omega_n,
        'omega_d': omega_d,
        'T_d': T_d,
        'T_d_half': T_d / 2,
        'K': K,
        'sqrt_1_minus_zeta2': sqrt_term
    }


# ============================================================================
# 模块级别的便捷函数
# ============================================================================

def get_available_shapers() -> List[str]:
    """
    获取所有可用的整形器类型
    
    返回:
        整形器类型名称列表
    """
    return ['ZV', 'ZVD', 'ZVDD', 'EI', 'MultiMode']


def compare_shapers(
    natural_frequency: float,
    damping_ratio: float = 0.0,
    shaper_types: Optional[List[str]] = None
) -> Dict[str, Dict]:
    """
    比较不同整形器的性能
    
    参数:
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        shaper_types: 要比较的整形器类型列表，默认全部
        
    返回:
        各整形器的性能参数字典
        
    示例:
        >>> results = compare_shapers(30.0, 0.05)
        >>> for name, data in results.items():
        ...     print(f"{name}: 脉冲数={data['num_pulses']}, 延迟={data['duration']:.4f}s")
    """
    if shaper_types is None:
        shaper_types = ['ZV', 'ZVD', 'ZVDD']
    
    results = {}
    
    for stype in shaper_types:
        try:
            shaper = create_shaper(stype, natural_frequency, damping_ratio)
            
            results[stype] = {
                'num_pulses': len(shaper.pulses),
                'duration': shaper.get_total_duration(),
                'pulse_times': shaper.get_pulse_times().tolist(),
                'pulse_amplitudes': shaper.get_pulse_amplitudes().tolist(),
                'amplitude_sum': sum(shaper.get_pulse_amplitudes())
            }
        except Exception as e:
            results[stype] = {'error': str(e)}
    
    return results
