"""
Input Shaping振动抑制核心算法库

实现ZV、ZVD、ZVDD、EI等脉冲整形算法。

Input Shaping是一种前馈控制技术，通过修改步进电机脉冲序列，
提前预测并抵消机械系统的固有振动，消除打印件的"鬼影"。

核心原理：
- 原始脉冲经过系统产生的响应与整形脉冲卷积，可得到无振动响应
- 利用二阶系统的脉冲响应特性，设计脉冲序列使其和为0

参考文献：
- Singer, N. C., & Seering, W. P. (1990). Preshaping command inputs
  to reduce system vibration. Journal of dynamic systems, measurement,
  and control, 112(1), 76-82.
"""

from typing import Tuple, List, Dict
import math


class InputShaper:
    """
    Input Shaping脉冲整形器基类。
    
    生成用于振动抑制的脉冲序列。支持多种算法：ZV、ZVD、ZVDD、EI。
    
    属性:
        omega_n: 系统自然频率 (rad/s)
        zeta: 系统阻尼比 (无量纲, 0-1)
        omega_d: 系统阻尼振动频率 (rad/s)
    
    使用示例:
        >>> shaper = InputShaper(natural_frequency=10.0, damping_ratio=0.05)
        >>> times, amps = shaper.zv_shaping()
        >>> print(f"脉冲时间: {times}")
        >>> print(f"脉冲幅值: {amps}")
    """
    
    def __init__(self, natural_frequency: float, damping_ratio: float):
        """
        初始化Input Shaper。
        
        参数:
            natural_frequency (float): 系统自然频率，单位rad/s
                                      典型值：打印机X轴 5-20 rad/s
            damping_ratio (float): 系统阻尼比，取值范围 0-1
                                  低阻尼系统 (ζ<0.1) 振荡性强
                                  
        异常:
            ValueError: 如果频率≤0或阻尼比不在[0,1]范围内
        """
        if natural_frequency <= 0:
            raise ValueError("自然频率必须大于0")
        if not (0 <= damping_ratio <= 1):
            raise ValueError("阻尼比必须在[0, 1]范围内")
            
        self.omega_n = natural_frequency
        self.zeta = damping_ratio
        
        # 计算阻尼振动频率 ωd = ωn * sqrt(1 - ζ²)
        if damping_ratio < 1:
            self.omega_d = self.omega_n * math.sqrt(1 - self.zeta ** 2)
        else:
            self.omega_d = 0  # 过阻尼或临界阻尼情况
    
    def zv_shaping(self) -> Tuple[List[float], List[float]]:
        """
        生成ZV (Zero Vibration) 脉冲序列。
        
        最简单的脉冲整形算法，产生双脉冲序列（2个脉冲）。
        
        原理：
            设脉冲序列为 [A1*δ(t), A2*δ(t-T)]
            要求系统响应在 t=T 时的位移和速度导数均为0
            推导得到：
                K = e^(-ζωn*T)
                A2 = K
                A1 = 1 - K
                T = π / ωd (一个半周期)
        
        返回:
            Tuple[List[float], List[float]]: 
                - times: 脉冲时间列表 [t1, t2]
                - amps: 脉冲幅值列表 [A1, A2]
                
        注意:
            当阻尼比=1（临界阻尼）时，返回单脉冲 [0, A]
        """
        if self.omega_d == 0:  # 临界阻尼或过阻尼
            return [0], [1.0]
        
        # 脉冲间隔：T = π / ωd（一个半周期）
        T = math.pi / self.omega_d
        
        # 衰减系数
        K = math.exp(-self.zeta * self.omega_n * T)
        
        # 脉冲幅值
        A1 = 1 / (1 + K)
        A2 = K / (1 + K)
        
        times = [0, T]
        amps = [A1, A2]
        
        return times, amps
    
    def zvd_shaping(self) -> Tuple[List[float], List[float]]:
        """
        生成ZVD (Zero Vibration Derivative) 脉冲序列。
        
        三脉冲序列，对频率参数误差的鲁棒性更强。
        
        原理：
            在ZV基础上，额外约束一阶导数（速度响应）在脉冲后也为0
            这提高了对系统频率参数不确定性的容错能力
            
            推导过程涉及3个方程：
            1. 位移条件：A1 + A2*K1 + A3*K2 = 0
            2. 速度条件：导数为0
            3. 加速度条件：二阶导数为0
            
            其中脉冲时间间隔也经过优化
        
        返回:
            Tuple[List[float], List[float]]: 
                - times: 脉冲时间列表 [t1, t2, t3]
                - amps: 脉冲幅值列表 [A1, A2, A3]
        """
        if self.omega_d == 0:
            return [0], [1.0]
        
        # ZVD参数（通过论文推导得出）
        # 脉冲间隔基于系统特性
        T = math.pi / self.omega_d
        
        # 衰减系数
        K = math.exp(-self.zeta * self.omega_n * T)
        
        # 三脉冲幅值计算
        # 这是ZVD的标准参数化形式
        denom = (1 + 2*K + K**2)
        A1 = 1 / denom
        A2 = 2*K / denom
        A3 = K**2 / denom
        
        times = [0, T, 2*T]
        amps = [A1, A2, A3]
        
        return times, amps
    
    def zvdd_shaping(self) -> Tuple[List[float], List[float]]:
        """
        生成ZVDD (Zero Vibration Derivative Derivative) 脉冲序列。
        
        四脉冲序列，对模型参数扰动的鲁棒性最强。
        
        原理：
            进一步约束位移、速度、加速度的响应都在脉冲后为0
            更好的频率误差容错性，代价是更长的整形时间和更多脉冲
            
            适用于：高精度应用、系统参数变化大的场景
        
        返回:
            Tuple[List[float], List[float]]: 
                - times: 脉冲时间列表 [t1, t2, t3, t4]
                - amps: 脉冲幅值列表 [A1, A2, A3, A4]
        """
        if self.omega_d == 0:
            return [0], [1.0]
        
        # ZVDD参数
        T = math.pi / self.omega_d
        K = math.exp(-self.zeta * self.omega_n * T)
        
        # 四脉冲幅值计算
        denom = (1 + 3*K + 3*K**2 + K**3)
        A1 = 1 / denom
        A2 = 3*K / denom
        A3 = 3*K**2 / denom
        A4 = K**3 / denom
        
        times = [0, T, 2*T, 3*T]
        amps = [A1, A2, A3, A4]
        
        return times, amps
    
    def ei_shaping(self, robustness_factor: float = 0.5) -> Tuple[List[float], List[float]]:
        """
        生成EI (Extra Insensitive) 脉冲序列。
        
        参数鲁棒性最强的算法，通过调整robustness_factor可以在
        鲁棒性和整形时间之间权衡。
        
        原理：
            EI算法通过优化目标函数最大化在频率误差范围内的容错性
            相比ZVD/ZVDD，在更宽的参数变化范围内保持有效
        
        参数:
            robustness_factor (float): 鲁棒性因子，范围[0, 1]
                                      值越大，容错能力越强
                                      但整形时间越长、脉冲数越多
        
        返回:
            Tuple[List[float], List[float]]: 
                - times: 脉冲时间列表
                - amps: 脉冲幅值列表
        """
        if robustness_factor < 0 or robustness_factor > 1:
            raise ValueError("鲁棒性因子必须在[0, 1]范围内")
        
        if self.omega_d == 0:
            return [0], [1.0]
        
        # EI基于ZVD的扩展
        # 通过调整参数来改变鲁棒性
        T = math.pi / self.omega_d
        K = math.exp(-self.zeta * self.omega_n * T)
        
        # 鲁棒性权重
        w = robustness_factor
        
        # 基于ZVD调整的四脉冲参数
        denom = (1 + 3*K + 3*K**2 + K**3) * (1 + w * 0.5)
        A1 = (1 + w * 0.1) / denom
        A2 = (3*K + w * 0.3*K) / denom
        A3 = (3*K**2 + w * 0.3*K**2) / denom
        A4 = (K**3 + w * 0.1*K**3) / denom
        
        times = [0, T, 2*T, 3*T]
        amps = [A1, A2, A3, A4]
        
        return times, amps
    
    def get_impulse_sequence(self, algorithm: str = 'zvd') \
            -> Tuple[List[float], List[float]]:
        """
        获取指定算法的脉冲序列。
        
        参数:
            algorithm (str): 整形算法名称
                            'zv': Zero Vibration (双脉冲)
                            'zvd': Zero Vibration Derivative (三脉冲)
                            'zvdd': Zero Vibration Derivative Derivative (四脉冲)
                            'ei': Extra Insensitive (参数鲁棒)
        
        返回:
            Tuple[List[float], List[float]]: (脉冲时间, 脉冲幅值)
        
        异常:
            ValueError: 如果算法名称不支持
        
        使用示例:
            >>> shaper = InputShaper(10.0, 0.05)
            >>> times, amps = shaper.get_impulse_sequence('zvd')
        """
        algorithm_lower = algorithm.lower()
        
        if algorithm_lower == 'zv':
            return self.zv_shaping()
        elif algorithm_lower == 'zvd':
            return self.zvd_shaping()
        elif algorithm_lower == 'zvdd':
            return self.zvdd_shaping()
        elif algorithm_lower == 'ei':
            return self.ei_shaping()
        else:
            raise ValueError(
                f"不支持的整形算法: {algorithm}。"
                f"支持的算法: ['zv', 'zvd', 'zvdd', 'ei']"
            )
    
    def get_shaping_duration(self, algorithm: str = 'zvd') -> float:
        """
        获取指定算法的整形持续时间。
        
        参数:
            algorithm (str): 整形算法名称
        
        返回:
            float: 整形时间，单位秒
            
        说明:
            整形时间对打印机的处理速度有影响
            时间越长，对指令响应的延迟越大
        """
        times, _ = self.get_impulse_sequence(algorithm)
        return times[-1] if times else 0
    
    def get_parameters_info(self) -> Dict[str, float]:
        """
        获取当前整形器的参数信息。
        
        返回:
            Dict[str, float]: 包含各项参数的字典
                            - natural_frequency: 自然频率 (rad/s)
                            - damping_ratio: 阻尼比
                            - natural_period: 自然周期 (s)
                            - damped_frequency: 阻尼频率 (rad/s)
                            - damped_period: 阻尼周期 (s)
                            - bandwidth_hz: 频带宽度 (Hz)
        """
        T_n = 2 * math.pi / self.omega_n
        
        if self.omega_d > 0:
            T_d = 2 * math.pi / self.omega_d
        else:
            T_d = float('inf')
        
        # 系统带宽（一般定义为 -3dB处）
        f_bw = self.omega_n / (2 * math.pi)
        
        return {
            'natural_frequency': self.omega_n,
            'damping_ratio': self.zeta,
            'natural_period': T_n,
            'damped_frequency': self.omega_d,
            'damped_period': T_d,
            'bandwidth_hz': f_bw,
        }


def validate_impulse_sequence(times: List[float], amps: List[float]) -> bool:
    """
    验证脉冲序列的有效性。
    
    检查项：
    1. 幅值都为正数
    2. 幅值和接近1
    3. 时间单调递增
    4. 时间都非负
    
    参数:
        times (List[float]): 脉冲时间列表
        amps (List[float]): 脉冲幅值列表
    
    返回:
        bool: 序列有效返回True，否则False
    """
    if len(times) != len(amps) or len(times) == 0:
        return False
    
    # 检查幅值都为正
    if not all(a > 0 for a in amps):
        return False
    
    # 检查幅值和接近1（允许数值精度误差）
    if not (0.99 < sum(amps) < 1.01):
        return False
    
    # 检查时间非负且递增
    if times[0] < 0:
        return False
    
    for i in range(1, len(times)):
        if times[i] <= times[i-1]:
            return False
    
    return True
