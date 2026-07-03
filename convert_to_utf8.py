import sys
import chardet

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

    # 检测文件编码
    detection = chardet.detect(raw_data)
    source_encoding = detection['encoding']
    confidence = detection['confidence']
    
    print(f"检测编码: {source_encoding} (检测准确度: {confidence:.2%})")

    if not source_encoding:
        print("无法确定文件编码，转换中止")
        return False

    if source_encoding.lower() in {'utf-8', 'utf-8-sig'}:
        print("文件已为 UTF-8 编码，无需转换")
        return True

    try:
        # 改用 replace 错误处理，避免忽略字节导致结构破坏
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
    if len(sys.argv) != 2:
        print("转换失败！请确保：")
        print("1. Keil5安装路径无中文或空格")
        print("2. 工程路径无空格（可以有中文）")
        sys.exit(1)
    
    success = detect_and_convert_encoding(sys.argv[1])
    sys.exit(0 if success else 1)