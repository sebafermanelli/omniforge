def calc(o, t=None):
    x = 0
    for i in o:
        if i[1] > 10:
            x = x + i[0] * i[1] * 0.9
        else:
            x = x + i[0] * i[1]
    if t == None:
        t = 0.21
    tx = int(x * t * 100) / 100
    if x > 1000:
        s = 0
    else:
        if x == 0:
            s = 0
        else:
            s = 15
    r = x + tx + s
    return [x, tx, s, r]
