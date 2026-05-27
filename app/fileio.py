import json
import os


PROJECT_FILE_EXT = ".cvproj"
PROJECT_FILE_FILTER = f"简历工程文件 (*{PROJECT_FILE_EXT})"


def save_project(file_path, resume_data):
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(resume_data, f, ensure_ascii=False, indent=2)
        return True, "保存成功"
    except Exception as e:
        return False, f"保存失败：{str(e)}"


def load_project(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return True, data, "加载成功"
    except json.JSONDecodeError:
        return False, None, "文件格式错误，无法解析"
    except FileNotFoundError:
        return False, None, "文件不存在"
    except Exception as e:
        return False, None, f"加载失败：{str(e)}"


def get_recent_files(config_path, max_count=10):
    if not os.path.exists(config_path):
        return []
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            files = json.load(f)
        return [f for f in files if os.path.exists(f)][:max_count]
    except Exception:
        return []


def add_recent_file(config_path, file_path, max_count=10):
    recent = get_recent_files(config_path, max_count)
    if file_path in recent:
        recent.remove(file_path)
    recent.insert(0, file_path)
    recent = recent[:max_count]
    try:
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(recent, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return recent
