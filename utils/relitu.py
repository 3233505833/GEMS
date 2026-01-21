from sklearn.metrics import confusion_matrix
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt

import numpy as np
import itertools


def plot_heatmap(true_column: list, pred_column: list, classes, savename=''):
    # 计算混淆矩阵
    print(len(true_column))
    print(len(pred_column))

    cm = confusion_matrix(true_column, pred_column)

    # 绘制热力图
    plt.figure(figsize=(12, 8), dpi=100)
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.binary)
    plt.title('Confusion Matrix')
    plt.colorbar()

    # 设置轴标签
    tick_marks = np.arange(len(classes))
    plt.xticks(tick_marks, classes, rotation=90)
    plt.yticks(tick_marks, classes)
    plt.ylabel('Actual label')
    plt.xlabel('Predict label')

    # 在热力图上标注数值
    for i, j in itertools.product(range(cm.shape[0]), range(cm.shape[1])):
        plt.text(j, i, format(cm[i, j], 'd'),
                 horizontalalignment="center",
                 color="red" if cm[i, j] > 0 else "black")

    # 保存和显示图像
    plt.tight_layout()
    plt.savefig(savename)
    plt.show()