import json
import copy


SECTION_KEYS = [
    "personal_info",
    "job_intention",
    "education",
    "work_experience",
    "skills",
    "projects",
    "honors",
    "self_evaluation",
]

SECTION_LABELS = {
    "personal_info": "个人信息",
    "job_intention": "求职意向",
    "education": "教育经历",
    "work_experience": "工作经历",
    "skills": "专业技能",
    "projects": "项目经验",
    "honors": "荣誉证书",
    "self_evaluation": "自我评价",
}

DEFAULT_SECTION_CONTENT = {
    "personal_info": "姓名：张三\n电话：138-0000-0000\n邮箱：zhangsan@email.com\n地址：北京市朝阳区",
    "job_intention": "期望职位：软件工程师\n期望城市：北京\n期望薪资：面议\n到岗时间：随时",
    "education": "2018.09 - 2022.06  XX大学  计算机科学与技术  本科\n主修课程：数据结构、操作系统、计算机网络、数据库原理",
    "work_experience": "2022.07 - 至今  XX科技有限公司  软件工程师\n负责后端服务开发与维护，参与系统架构设计",
    "skills": "Python / Java / JavaScript\nMySQL / Redis / MongoDB\nGit / Docker / Linux",
    "projects": "2023.01 - 2023.06  智能推荐系统\n基于协同过滤算法，实现个性化内容推荐，日活用户提升30%",
    "honors": "2021年 国家奖学金\n2020年 ACM程序设计竞赛省级一等奖",
    "self_evaluation": "具备扎实的编程基础与良好的团队协作能力，善于学习新技术，对工作充满热情。",
}


def _make_template(tid, name, category, desc, color_scheme, font_config, page_margin, section_order, section_overrides):
    return {
        "id": tid,
        "name": name,
        "category": category,
        "description": desc,
        "color_scheme": color_scheme,
        "font_config": font_config,
        "page_margin": page_margin,
        "section_order": section_order,
        "section_overrides": section_overrides,
    }


TEMPLATES = [
    _make_template(
        tid="simple_business",
        name="简约商务",
        category="通用版",
        desc="简洁大方的商务风格，适合大多数岗位",
        color_scheme={
            "primary": "#2C3E50",
            "secondary": "#7F8C8D",
            "accent": "#3498DB",
            "bg": "#FFFFFF",
            "section_bg": "#F8F9FA",
            "divider": "#DEE2E6",
            "text": "#2C3E50",
            "text_secondary": "#6C757D",
        },
        font_config={
            "heading_family": "Microsoft YaHei",
            "body_family": "Microsoft YaHei",
            "heading_size": 14,
            "body_size": 10,
            "heading_weight": "bold",
            "body_weight": "normal",
            "line_spacing": 1.5,
            "paragraph_spacing": 6,
        },
        page_margin={"top": 20, "bottom": 20, "left": 25, "right": 25},
        section_order=SECTION_KEYS[:],
        section_overrides={},
    ),
    _make_template(
        tid="tech_focus",
        name="技术岗",
        category="职场版",
        desc="突出技术能力与项目经验，适合IT/互联网岗位",
        color_scheme={
            "primary": "#1A1A2E",
            "secondary": "#16213E",
            "accent": "#0F3460",
            "bg": "#FFFFFF",
            "section_bg": "#F0F4F8",
            "divider": "#0F3460",
            "text": "#1A1A2E",
            "text_secondary": "#5A6C7D",
        },
        font_config={
            "heading_family": "Microsoft YaHei",
            "body_family": "Consolas",
            "heading_size": 13,
            "body_size": 10,
            "heading_weight": "bold",
            "body_weight": "normal",
            "line_spacing": 1.4,
            "paragraph_spacing": 4,
        },
        page_margin={"top": 15, "bottom": 15, "left": 20, "right": 20},
        section_order=["personal_info", "job_intention", "skills", "projects", "work_experience", "education", "honors", "self_evaluation"],
        section_overrides={
            "skills": {"heading_icon": "⚙", "emphasis": True},
            "projects": {"heading_icon": "🚀", "emphasis": True},
        },
    ),
    _make_template(
        tid="fresh_grad",
        name="应届生",
        category="校园版",
        desc="突出教育背景与校园经历，适合应届毕业生",
        color_scheme={
            "primary": "#2E86AB",
            "secondary": "#A23B72",
            "accent": "#F18F01",
            "bg": "#FFFFFF",
            "section_bg": "#FFF8F0",
            "divider": "#2E86AB",
            "text": "#333333",
            "text_secondary": "#666666",
        },
        font_config={
            "heading_family": "Microsoft YaHei",
            "body_family": "Microsoft YaHei",
            "heading_size": 14,
            "body_size": 10,
            "heading_weight": "bold",
            "body_weight": "normal",
            "line_spacing": 1.6,
            "paragraph_spacing": 8,
        },
        page_margin={"top": 20, "bottom": 20, "left": 25, "right": 25},
        section_order=["personal_info", "job_intention", "education", "skills", "projects", "honors", "self_evaluation", "work_experience"],
        section_overrides={
            "education": {"heading_icon": "🎓", "emphasis": True},
            "honors": {"heading_icon": "🏆", "emphasis": True},
        },
    ),
    _make_template(
        tid="creative",
        name="创意风格",
        category="通用版",
        desc="设计感强，色彩鲜明，适合创意类岗位",
        color_scheme={
            "primary": "#6C5CE7",
            "secondary": "#A29BFE",
            "accent": "#FD79A8",
            "bg": "#FFFFFF",
            "section_bg": "#F8F0FF",
            "divider": "#6C5CE7",
            "text": "#2D3436",
            "text_secondary": "#636E72",
        },
        font_config={
            "heading_family": "Microsoft YaHei",
            "body_family": "Microsoft YaHei",
            "heading_size": 15,
            "body_size": 10,
            "heading_weight": "bold",
            "body_weight": "normal",
            "line_spacing": 1.5,
            "paragraph_spacing": 6,
        },
        page_margin={"top": 20, "bottom": 20, "left": 25, "right": 25},
        section_order=SECTION_KEYS[:],
        section_overrides={},
    ),
]


class TemplateManager:
    def __init__(self):
        self._templates = {t["id"]: t for t in TEMPLATES}

    def get_template(self, template_id):
        return copy.deepcopy(self._templates.get(template_id))

    def get_all_templates(self):
        return [copy.deepcopy(t) for t in self._templates.values()]

    def get_templates_by_category(self, category):
        return [copy.deepcopy(t) for t in self._templates.values() if t["category"] == category]

    def get_categories(self):
        return list(dict.fromkeys(t["category"] for t in self._templates.values()))

    def create_resume_data(self, template_id):
        template = self.get_template(template_id)
        if not template:
            return None
        return {
            "template_id": template_id,
            "section_order": list(template["section_order"]),
            "sections": {
                key: {
                    "visible": True,
                    "content": DEFAULT_SECTION_CONTENT.get(key, ""),
                    "style": {},
                }
                for key in template["section_order"]
            },
            "custom_sections": [],
            "global_style": {
                "font_family": template["font_config"]["body_family"],
                "font_size": template["font_config"]["body_size"],
                "font_weight": template["font_config"]["body_weight"],
                "font_color": template["color_scheme"]["text"],
                "line_spacing": template["font_config"]["line_spacing"],
                "paragraph_spacing": template["font_config"]["paragraph_spacing"],
                "alignment": "left",
            },
            "page_layout": {
                "margin": template["page_margin"],
                "page_size": "A4",
            },
            "color_scheme": template["color_scheme"],
        }

    def apply_template_to_content(self, template_id, existing_sections):
        template = self.get_template(template_id)
        if not template:
            return existing_sections
        new_sections = {}
        for key in template["section_order"]:
            if key in existing_sections:
                new_sections[key] = existing_sections[key]
            else:
                new_sections[key] = {
                    "visible": True,
                    "content": DEFAULT_SECTION_CONTENT.get(key, ""),
                    "style": {},
                }
        return new_sections
