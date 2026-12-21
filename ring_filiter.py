import numpy as np

def average(data: np.ndarray):
    return sum(data) / len(data)

def pow_average(data: np.ndarray, p: int):
    """"""
    data = np.power(data, [2.5])
    return np.sqrt(sum(data) / len(data))

if __name__ == "__main__":
    data = np.array([1, 1, 1, 2, 3])
    a = average(data)
    p = pow_average(data)
    print(f"算术平均值: {a}, 幂平均值: {p}")