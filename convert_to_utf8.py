import sys
import os
import chardet

# 置信度阈值：低于此值时启动多编码尝试，解决混合编码导致的误判
CONFIDENCE_THRESHOLD = 0.80

# 中文环境常见编码候选列表（按优先级排序）
CANDIDATE_ENCODINGS = [
    'gbk', 'gb2312', 'gb18030',  # 简体中文
    'big5',                        # 繁体中文
    'utf-8', 'utf-8-sig',          # UTF-8
    'shift_jis', 'euc-jp',         # 日文
    'euc-kr',                      # 韩文
    'cp1250', 'iso-8859-1'         # 西欧/回退
]

def try_decode(raw_data, encoding):
    """尝试用指定编码解码，返回 (是否成功, 解码内容, 错误数)"""
    try:
        decoded = raw_data.decode(encoding)
        # 统计替换字符数量（解码失败的位置）
        error_count = decoded.count('\ufffd')
        return True, decoded, error_count
    except (UnicodeDecodeError, LookupError):
        return False, None, -1

def detect_encoding_robust(raw_data):
    """
    增强的编码检测：
    1. 先用 chardet 检测
    2. 如果置信度低（如遇到混合编码），遍历候选编码列表逐一尝试
    3. 选择解码错误最少的编码
    """
    detection = chardet.detect(raw_data)
    chardet_encoding = detection['encoding']
    confidence = detection['confidence']

    print(f"chardet 检测: {chardet_encoding} (置信度: {confidence:.2%})")

    # 高置信度，直接使用
    if confidence >= CONFIDENCE_THRESHOLD and chardet_encoding:
        return chardet_encoding, confidence

    # ===== 低置信度处理：启动多编码尝试 =====
    print(f"⚠ 置信度低于 {CONFIDENCE_THRESHOLD:.0%}，可能存在混合编码，启动多编码尝试...")

    best_encoding = None
    best_error_count = float('inf')
    best_confidence = 0.0
    results = []

    # 构建候选列表：chardet 结果 + 预设列表（去重）
    candidates = []
    if chardet_encoding:
        candidates.append(chardet_encoding)
    for enc in CANDIDATE_ENCODINGS:
        if enc not in candidates:
            candidates.append(enc)

    for enc in candidates:
        success, decoded, error_count = try_decode(raw_data, enc)
        if success:
            results.append((enc, error_count, len(decoded)))
            print(f"  尝试 {enc:12s}: 解码成功, 替换字符数={error_count}, 总字符数={len(decoded)}")
            if error_count < best_error_count:
                best_error_count = error_count
                best_encoding = enc
                best_confidence = 1.0 - (error_count / max(len(decoded), 1))
        else:
            print(f"  尝试 {enc:12s}: 解码失败")

    if best_encoding:
        print(f"\n✓ 最佳编码: {best_encoding} (替换字符数: {best_error_count})")
        return best_encoding, best_confidence
    else:
        print("\n✗ 所有候选编码均解码失败")
        return None, 0.0

def detect_and_convert_encoding(filename):
    try:
        with open(filename, 'rb') as file:
            raw_data = file.read()
    except FileNotFoundError:
        print(f"错误：文件 '{filename}' 未找到")
        return False
    except PermissionError:
        print(f"错误：没有权限读取文件 '{filename}'")
        return False

    if not raw_data:
        print("文件为空，无需转换")
        return True

    # ===== 使用增强的编码检测 =====
    source_encoding, confidence = detect_encoding_robust(raw_data)

    if not source_encoding:
        print("无法确定文件编码，转换中止")
        return False

    if source_encoding.lower() in {'utf-8', 'utf-8-sig'}:
        print("文件已为 UTF-8 编码，无需转换")
        return True

    try:
        # 使用 replace 错误处理，避免忽略字节导致结构破坏
        decoded_content = raw_data.decode(source_encoding, errors='replace')
    except LookupError:
        print(f"不支持的编码格式: {source_encoding}")
        return False

    try:
        # 写入时禁用换行符自动转换
        with open(filename, 'w', encoding='utf-8', newline='') as file:
            file.write(decoded_content)
        print("文件已成功转换为 UTF-8 编码")
        return True
    except PermissionError:
        print(f"错误：没有权限写入文件 '{filename}'")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("转换失败：未检测到传入的文件路径！")
        print("请检查 Keil 中的 Command 配置是否正确。")
        sys.exit(1)
    
    # 【关键修改】：将所有被空格截断的参数重新拼接为一个完整路径
    # 例如把 ['C:\My', 'Project\main.c'] 合并为 'C:\My Project\main.c'
    filename = " ".join(sys.argv[1:])
    
    # 规范化路径（将反斜杠转为正斜杠，兼容性更好）
    filename = os.path.normpath(filename)
    
    # 检查文件是否存在，给出更精准的报错
    if not os.path.exists(filename):
        print(f"错误：找不到文件 '{filename}'")
        print("可能原因：路径包含特殊字符或未加双引号导致解析异常。")
        sys.exit(1)
        
    success = detect_and_convert_encoding(filename)
    sys.exit(0 if success else 1)
