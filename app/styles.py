COLOR_SCHEMES = {
    "浅色经典": {
        "primary": "#2C3E50",
        "secondary": "#7F8C8D",
        "accent": "#3498DB",
        "bg": "#FFFFFF",
        "section_bg": "#F8F9FA",
        "divider": "#DEE2E6",
        "text": "#2C3E50",
        "text_secondary": "#6C757D",
    },
    "深色商务": {
        "primary": "#1A1A2E",
        "secondary": "#16213E",
        "accent": "#0F3460",
        "bg": "#FFFFFF",
        "section_bg": "#F0F4F8",
        "divider": "#0F3460",
        "text": "#1A1A2E",
        "text_secondary": "#5A6C7D",
    },
    "温暖橙调": {
        "primary": "#E17055",
        "secondary": "#FDCB6E",
        "accent": "#E17055",
        "bg": "#FFFFFF",
        "section_bg": "#FFF3E0",
        "divider": "#E17055",
        "text": "#2D3436",
        "text_secondary": "#636E72",
    },
    "清新绿意": {
        "primary": "#00B894",
        "secondary": "#55EFC4",
        "accent": "#00B894",
        "bg": "#FFFFFF",
        "section_bg": "#E8F8F5",
        "divider": "#00B894",
        "text": "#2D3436",
        "text_secondary": "#636E72",
    },
    "优雅紫韵": {
        "primary": "#6C5CE7",
        "secondary": "#A29BFE",
        "accent": "#FD79A8",
        "bg": "#FFFFFF",
        "section_bg": "#F8F0FF",
        "divider": "#6C5CE7",
        "text": "#2D3436",
        "text_secondary": "#636E72",
    },
    "暗夜模式": {
        "primary": "#DFE6E9",
        "secondary": "#B2BEC3",
        "accent": "#74B9FF",
        "bg": "#2D3436",
        "section_bg": "#353B48",
        "divider": "#636E72",
        "text": "#DFE6E9",
        "text_secondary": "#B2BEC3",
    },
}

FONT_FAMILIES = [
    "Microsoft YaHei",
    "SimSun",
    "SimHei",
    "KaiTi",
    "FangSong",
    "Arial",
    "Times New Roman",
    "Consolas",
    "Courier New",
]

FONT_SIZES = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 36]

FONT_WEIGHTS = {
    "正常": "normal",
    "粗体": "bold",
}

ALIGNMENTS = {
    "左对齐": "left",
    "居中": "center",
    "右对齐": "right",
    "两端对齐": "justify",
}

PAGE_SIZES = {
    "A4": (210, 297),
    "Letter": (216, 279),
}

DEFAULT_PAGE_SIZE = "A4"
DEFAULT_MARGIN = {"top": 20, "bottom": 20, "left": 25, "right": 25}


def apply_color_scheme(resume_data, scheme_name):
    if scheme_name in COLOR_SCHEMES:
        resume_data["color_scheme"] = dict(COLOR_SCHEMES[scheme_name])
    return resume_data
