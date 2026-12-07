"""中位切分调色板量化（仅标准库）。

规则：
- 按 RGB 跨度最大通道把像素反复对半切到 k 盒（并列取最小通道号）。
- 每盒逐通道均值四舍五入（.5 进位）为调色板色。
- MedianCut 为每盒缓存三通道最小/最大与当前已排序通道；切分时只重排
  被切盒子并累加 resorts，未重排盒子不重建任何索引。
- 映射取欧氏最近（比较平方距离），并列取小索引；max_error 与映射同源。
"""


def _check_pixels(pixels):
    """校验像素序列，错误信息带规定前缀。"""
    if len(pixels) == 0:
        raise ValueError("空图像: 像素序列为空")
    for p in pixels:
        try:
            length = len(p)
        except TypeError:
            raise TypeError("像素: 每个像素必须是长度为 3 的序列")
        if length != 3:
            raise TypeError("像素: 每个像素必须是长度为 3 的三元组")
        for c in p:
            # bool 是 int 的子类，但 type(c) is int 会将其排除
            if type(c) is not int:
                raise TypeError("通道类型: 通道值必须是 int")
            if c < 0 or c > 255:
                raise ValueError("通道范围: 通道值必须落在 0..255")


def _check_palette(pal):
    """校验调色板。"""
    if len(pal) == 0:
        raise ValueError("调色板: 调色板不能为空")
    for item in pal:
        try:
            length = len(item)
        except TypeError:
            raise TypeError("调色板项: 调色板项必须是长度为 3 的序列")
        if length != 3:
            raise TypeError("调色板项: 调色板项必须是长度为 3 的三元组")
        for c in item:
            if type(c) is not int:
                raise TypeError("调色板项类型: 调色板通道值必须是 int")


def _check_k(k):
    if type(k) is not int:
        raise TypeError("k 类型: k 必须是 int")
    if k <= 0:
        raise ValueError("k: k 必须为正整数")


def _nearest_index(pixel, pal):
    """欧氏平方距离最近的调色板索引，并列取小索引。"""
    pr, pg, pb = pixel
    best_j = 0
    best_d = None
    for j, q in enumerate(pal):
        dr = pr - q[0]
        dg = pg - q[1]
        db = pb - q[2]
        d = dr * dr + dg * dg + db * db
        if best_d is None or d < best_d:
            best_d = d
            best_j = j
    return best_j


def quantize(pixels, pal):
    """映射每个像素到最近调色板色的索引。"""
    _check_pixels(pixels)
    _check_palette(pal)
    return [_nearest_index(p, pal) for p in pixels]


def max_error(pixels, pal):
    """最大通道误差，使用与 quantize 完全相同的最近色映射。"""
    _check_pixels(pixels)
    _check_palette(pal)
    worst = 0
    for p in pixels:
        q = pal[_nearest_index(p, pal)]
        e = abs(p[0] - q[0])
        d = abs(p[1] - q[1])
        if d > e:
            e = d
        d = abs(p[2] - q[2])
        if d > e:
            e = d
        if e > worst:
            worst = e
    return worst


class Box:
    """中位切分盒子：缓存三通道最小/最大、通道和与已排序通道。"""

    __slots__ = ("pixels", "lo", "hi", "sums", "sorted_chan")

    def __init__(self, pixels, sorted_chan=None):
        self.pixels = pixels
        self.sorted_chan = sorted_chan
        first = pixels[0]
        r0 = g0 = b0 = first
        rmin = rmax = first[0]
        gmin = gmax = first[1]
        bmin = bmax = first[2]
        sr = sg = sb = 0
        for p in pixels:
            r, g, b = p
            sr += r
            sg += g
            sb += b
            if r < rmin:
                rmin = r
            elif r > rmax:
                rmax = r
            if g < gmin:
                gmin = g
            elif g > gmax:
                gmax = g
            if b < bmin:
                bmin = b
            elif b > bmax:
                bmax = b
        self.lo = (rmin, gmin, bmin)
        self.hi = (rmax, gmax, bmax)
        self.sums = (sr, sg, sb)

    def ranges(self):
        return (self.hi[0] - self.lo[0],
                self.hi[1] - self.lo[1],
                self.hi[2] - self.lo[2])

    def mean_color(self):
        n = len(self.pixels)
        # 四舍五入 .5 进位：floor(mean + 0.5) 的纯整数形式
        denom = 2 * n
        return ((2 * self.sums[0] + n) // denom,
                (2 * self.sums[1] + n) // denom,
                (2 * self.sums[2] + n) // denom)

    def split(self, channel, cut):
        """沿 channel 按像素数对半切，返回两个子盒。

        惰性重排：仅当该盒缓存的已排序通道不是 channel 时才排序，
        并把重排次数加一；子盒继承已排序通道，不重建任何索引。
        等值像素也按计数拆开，保证 k 可超过不同颜色数。
        """
        if self.sorted_chan != channel:
            self.pixels.sort(key=lambda p, c=channel: p[c])
            self.sorted_chan = channel
            cut._resorts += 1
        px = self.pixels
        boundary = len(px) // 2
        left = Box(px[:boundary], sorted_chan=channel)
        right = Box(px[boundary:], sorted_chan=channel)
        return left, right


class MedianCut:
    """中位切分调色板量化。"""

    def __init__(self, pixels):
        """构造：校验像素并规范化存储（与输入序无关的确定性基础）。"""
        _check_pixels(pixels)
        # 规范副本：同一像素多重集无论输入顺序如何，初始状态完全一致
        self._canonical = sorted(pixels)
        self._splits = 0
        self._resorts = 0

    def build(self, k):
        """切分到 k 盒并返回调色板。"""
        _check_k(k)
        # 每次 build 重新计数
        self._splits = 0
        self._resorts = 0
        boxes = [Box(list(self._canonical))]
        while len(boxes) < k:
            best_i = -1
            best_range = -1
            best_chan = 0
            # 扫描选盒：仅考虑可切盒（像素数 >= 2）。取最大跨度，
            # 跨度并列（含全部为 0 的纯色盒）时取最靠前的盒子，
            # 配合规范化存储使整个过程与输入序无关。
            for i, box in enumerate(boxes):
                if len(box.pixels) < 2:
                    continue
                r0, r1, r2 = box.ranges()
                if r0 >= r1 and r0 >= r2:
                    mr, mc = r0, 0
                elif r1 >= r2:
                    mr, mc = r1, 1
                else:
                    mr, mc = r2, 2
                if mr > best_range:
                    best_range = mr
                    best_i = i
                    best_chan = mc
            if best_i < 0:
                # 所有盒子都只剩单个像素，无法继续切分
                break
            box = boxes[best_i]
            left, right = box.split(best_chan, self)
            boxes[best_i:best_i + 1] = [left, right]
            self._splits += 1
        # 调色板按颜色字典序输出，保证顺序规范化
        return sorted(b.mean_color() for b in boxes)

    def resorts(self):
        """盒子重排次数。"""
        return self._resorts

    def split_count(self):
        """切分次数。"""
        return self._splits

    def reset_stats(self):
        """清零切分与重排计数。"""
        self._splits = 0
        self._resorts = 0


def palette(pixels, k):
    """生成 k 色调色板（k 超过不同颜色数时返回实际可切出的盒数）。"""
    return MedianCut(pixels).build(k)
