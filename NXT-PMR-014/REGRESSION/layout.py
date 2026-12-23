import os
import sys

TARGET = "cad/PWR/NXT-PWR.kicad_pcb"

# 每个条目: (uuid, 旧完整块, 新完整块)
# 仅替换给定 uuid 精确匹配的完整 segment 文本块，保留其余字节。
REPLACEMENTS = [
    (
        "601ab20f-18de-584b-a377-f39f3e16fa47",
        '\t(segment\n\t\t(start 104.5 36.1)\n\t\t(end 102.4 34)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "601ab20f-18de-584b-a377-f39f3e16fa47")\n\t)',
        '\t(segment\n\t\t(start 103.9 35.5)\n\t\t(end 102.4 34)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "601ab20f-18de-584b-a377-f39f3e16fa47")\n\t)',
    ),
    (
        "e3f610ce-8192-5cb5-947f-d50d76977d42",
        '\t(segment\n\t\t(start 114.9 40.5)\n\t\t(end 110.5 36.1)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "e3f610ce-8192-5cb5-947f-d50d76977d42")\n\t)',
        '\t(segment\n\t\t(start 114.9 39.9)\n\t\t(end 110.5 35.5)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "e3f610ce-8192-5cb5-947f-d50d76977d42")\n\t)',
    ),
    (
        "f02455a3-9c61-5417-b680-28fab32d09ca",
        '\t(segment\n\t\t(start 110.5 36.1)\n\t\t(end 104.5 36.1)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "f02455a3-9c61-5417-b680-28fab32d09ca")\n\t)',
        '\t(segment\n\t\t(start 110.5 35.5)\n\t\t(end 103.9 35.5)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "f02455a3-9c61-5417-b680-28fab32d09ca")\n\t)',
    ),
    (
        "ffab7431-ea66-5c58-826c-0ebdb8dd7da0",
        '\t(segment\n\t\t(start 114.9 48.3)\n\t\t(end 114.9 40.5)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "ffab7431-ea66-5c58-826c-0ebdb8dd7da0")\n\t)',
        '\t(segment\n\t\t(start 114.9 48.3)\n\t\t(end 114.9 39.9)\n\t\t(width 0.3)\n\t\t(layer "F.Cu")\n\t\t(net 5)\n\t\t(uuid "ffab7431-ea66-5c58-826c-0ebdb8dd7da0")\n\t)',
    ),
]


def main():
    if not os.path.isfile(TARGET):
        print("失败：目标文件不存在：" + TARGET)
        return 1

    with open(TARGET, "rb") as f:
        data = f.read()

    text = data.decode("utf-8")

    # 检查每个旧块唯一
    for uuid, old, new in REPLACEMENTS:
        cnt = text.count(old)
        if cnt != 1:
            print("失败：uuid %s 的完整块出现次数为 %d，非唯一，未写入。" % (uuid, cnt))
            return 1

    # 执行替换并统计六处坐标替换
    new_text = text
    coord_changes = 0
    for uuid, old, new in REPLACEMENTS:
        new_text = new_text.replace(old, new, 1)
        # 统计该块内坐标变化数（start/end 的 x/y 变化）
        old_lines = old.split("\n")
        new_lines = new.split("\n")
        for ol, nl in zip(old_lines, new_lines):
            if ol != nl:
                coord_changes += 1

    if coord_changes != 6:
        print("失败：坐标替换处数为 %d，非 6，未写入。" % coord_changes)
        return 1

    # 校验：新文本中每个新块唯一
    for uuid, old, new in REPLACEMENTS:
        if new_text.count(new) != 1:
            print("失败：uuid %s 替换后新块不唯一，未写入。" % uuid)
            return 1

    # 校验：旧块已不存在
    for uuid, old, new in REPLACEMENTS:
        if old in new_text:
            print("失败：uuid %s 旧块仍存在，未写入。" % uuid)
            return 1

    with open(TARGET, "wb") as f:
        f.write(new_text.encode("utf-8"))

    print("成功：已按 uuid 精确替换 4 个 segment 块，共 6 处坐标替换，其余字节保留。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
