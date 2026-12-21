from enum import Enum
from functools import partial

class StateMechine:
    """
    基础的状态机
    """

    def __init__(self, states: dict, start, default = None):
        """初始化状态机

        Note:
            1. 状态机的状态转换和迭代没有实现互斥，如果要在不同的线程操作state和iteration，
               请手动加锁

            2. state_function(last_state: 上一个状态, argv: 参数列表) -> Any

        Args:
            enum_class(Enum): 传入枚举类的对象
            states (dict): 列表元素是一个字典:{index, func}
                           state_function定义见上方
                           任意返回值。如果返回值为空，将不会转移状态
            start: 初始状态
            default: 默认函数，如果当前状态不在states表中，就会调用default
        """
        self.__state_set = states # 状态集合
        self.__last_state = None # 上一个状态，如果是没有跳转过状态，为None
        self.__state = start # 当前状态
        
        if (default != None):
            self.__default = default # 缺省状态函数
            setattr(self, "iteration", self.__iteration_def)
        else:
            setattr(self, "iteration", self.__iteration_undef)
    
    def iteration(self, argv):
        """迭代函数

        Args:
            argv (_type_): 传入的参数，传入初始化时states表内对应的函数
        """
        pass

    @property
    def state(self):
        return self.__state
    
    @state.setter
    def state(self, new_state):
        self.__last_state = self.__state
        self.__state = new_state

    @property
    def last_state(self):
        return self.__last_state

    def __iteration_def(self, argv = None):
        """带缺省函数"""
        self.__last_state = self.__state
        func = self.__state_set.get(self.__state)
        # 带缺省函数
        if func:
            ret = func(self.__last_state, argv)
        else:
            ret = self.__default(self.__last_state, argv)
        # 允许不返回值
        if ret:
            self.__state = ret

    def __iteration_undef(self, argv = None):
        """不带缺省函数"""
        self.__last_state = self.__state
        ret = self.__state_set[self.__state](self.__last_state, argv)
        # 允许不返回值
        if ret:
            self.__state = ret


if __name__ == "__main__":
    class TestState(Enum):
        apple = 1
        bravo = 2
        charile = 3

    sm = StateMechine({TestState.apple: lambda : TestState.bravo,
                       TestState.bravo: lambda : TestState.charile,
                       TestState.charile: lambda : TestState.apple},
                       TestState.apple)
    for x in range(10):
        sm.iteration()
        print(sm.__state())