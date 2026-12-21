from logging import getLogger
logger = getLogger(__name__)

class BaseParamScroll:
    def __init__(self):
        self.__step = 1
        self.__index = 0

    def __len__(self):
        logger.info(f"Expect __len__ in object '{self}', which undefined.")
        return 0
    
    def __getitem__(self, key):
        logger.info(f"Expect __getitem__ in object '{self}', which undefined.")
        return None
    
    def __setitem__(self, key, value):
        logger.info(f"Expect __setitem in object '{self}', which undefined.")

    def __inc_value(self):
        self_len = len(self)
        if self_len is not None and self_len > 0:
            self.__index = self.__index % self_len
            val = self[self.__index]
            self[self.__index] = val + self.__step
            logger.debug(f"Increase: {self}[{self.__index}]: {val} -> {self[self.__index]}")

    def __dec_value(self):
        self_len = len(self)
        if self_len is not None and self_len > 0:
            self.__index = self.__index % self_len
            val = self[self.__index]
            self[self.__index] = val - self.__step
            logger.debug(f"Decrease: {self}[{self.__index}]: {val} -> {self[self.__index]}")

    def __inc_index(self):
        self_len = len(self)
        if self_len is not None and self_len > 0:
            index = (self.__index + 1) % self_len
            logger.debug(f"Select: {self.__index} -> {index}")
            self.__index = index

    def __dec_index(self):
        self_len = len(self)
        if self_len is not None and self_len > 0:
            index = (self.__index - 1) % self_len
            logger.debug(f"Select: {self.__index} -> {index}")
            self.__index = index

    def keybinds(self, step = 1):
        self.__step = step
        return {
            "i": self.__inc_value,
            "k": self.__dec_value,
            "j": self.__dec_index,
            "l": self.__inc_index
        }

class ParamScroll(BaseParamScroll):
    __param_scroll__ = []
    
    def __init__(self):
        super().__init__()
        self.__length_list = []

    def __len__(self):
        if len(self.__length_list) == 0:
            attr_sum = 0
            for attr in self.__param_scroll__:
                attr_sum += len(attr)
                self.__length_list.append(attr_sum)

        return self.__length_list[-1]

    def __getindex(self, key) -> tuple[int, int]:
        """定位key在item的index
        """
        if key > len(self):
            raise IndexError()
        
        item = 0
        if key > self.__length_list[0]: 
            for x in range(1, len(self.__length_list)-1):
                if self.__length_list[x] > key: # 进入范围，可以返回item
                    key -= self.__length_list[x-1]
                    item = x
        return item, key
    
    def __getitem__(self, key):
        item, key = self.__getindex(key)
        return getattr(self, self.__param_scroll__[item][key])

    def __setitem__(self, key, value):
        item, key = self.__getindex(key)
        return setattr(self, self.__param_scroll__[item][key], value)
    
    def __str__(self):
        ret = ""
        for attr in self.__param_scroll__:
            ret += f"{attr}: {str(getattr(self, attr))}"
