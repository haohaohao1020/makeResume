import re
from collections import Counter


WEAK_WORDS = {
    "zh_CN": [
        "我", "我的", "觉得", "认为", "可能", "一般", "还行", "不错",
        "了解", "知道", "学过", "做过", "参与",
    ],
    "zh_TW": [
        "我", "我的", "覺得", "認為", "可能", "一般", "還行", "不錯",
        "瞭解", "知道", "學過", "做過", "參與",
    ],
}

STRONG_WORDS = {
    "zh_CN": [
        "主导", "负责", "主导", "设计", "开发", "优化", "提升", "实现",
        "完成", "带领", "推动", "创新", "建立", "管理",
    ],
    "zh_TW": [
        "主導", "負責", "設計", "開發", "優化", "提升", "實現",
        "完成", "帶領", "推動", "創新", "建立", "管理",
    ],
}

NUMBER_PATTERN = re.compile(r'\d+')


class ResumeOptimizer:
    def __init__(self):
        self._lang = "zh_CN"

    def set_language(self, lang):
        self._lang = lang if lang in WEAK_WORDS else "zh_CN"

    def analyze(self, resume_data):
        suggestions = []
        sections = resume_data.get("sections", {})

        for key, section in sections.items():
            if key == "_custom":
                continue
            content = section.get("content", "")
            sec_suggestions = self._analyze_section(key, content)
            suggestions.extend(sec_suggestions)

        custom = sections.get("_custom", [])
        for sec in custom:
            content = sec.get("content", "")
            title = sec.get("title", "")
            sec_suggestions = self._analyze_section("custom", content, title)
            suggestions.extend(sec_suggestions)

        suggestions.extend(self._analyze_overall(resume_data))

        if not suggestions:
            suggestions.append({
                "type": "success",
                "title": "分析完成",
                "message": "未发现明显问题，简历内容良好！"
            })

        return suggestions

    def _analyze_section(self, section_key, content, title=None):
        suggestions = []
        content = content.strip()
        if not content:
            return []

        section_title = title or self._get_section_name(section_key)
        char_count = len(content)
        line_count = len([l for l in content.split("\n") if l.strip()])

        if char_count < 20:
            suggestions.append({
                "type": "warning",
                "section": section_title,
                "title": "内容过短",
                "message": f"「{section_title}内容偏少（{char_count}字），建议补充更多细节"
            })

        if section_key == "work_experience":
            suggestions.extend(self._check_weak_words(section_title, content))
            suggestions.extend(self._check_numbers(section_title, content))
            if char_count > 0 and char_count < 50:
                suggestions.append({
                    "type": "info",
                    "section": section_title,
                    "title": "建议量化成果",
                    "message": f"「{section_title}建议补充具体数据和成果"
                })

        if section_key == "projects":
            suggestions.extend(self._check_weak_words(section_title, content))
            suggestions.extend(self._check_numbers(section_title, content))

        if section_key == "skills":
            if char_count < 30:
                suggestions.append({
                    "type": "info",
                    "section": section_title,
                    "title": "技能描述",
                    "message": "建议详细描述技能掌握程度"
                })

        if section_key == "self_evaluation":
            if char_count > 200:
                suggestions.append({
                    "type": "info",
                    "section": section_title,
                    "title": "自我评价过长",
                    "message": "建议精简在200字以内"
                })
            suggestions.extend(self._check_first_person(section_title, content))

        return suggestions

    def _check_weak_words(self, section_title, content):
        suggestions = []
        weak_words = WEAK_WORDS.get(self._lang, [])
        found = []
        for word in weak_words:
            if word and word in content:
                found.append(word)
        if found:
            suggestions.append({
                "type": "warning",
                "section": section_title,
                "title": "措辞建议",
                "message": f"建议替换模糊表述",
                "details": f"可考虑替换：" + "、".join(found[:5])
            })
        return suggestions

    def _check_numbers(self, section_title, content):
        suggestions = []
        numbers = NUMBER_PATTERN.findall(content)
        if len(numbers) < 2:
            suggestions.append({
                "type": "info",
                "info": section_title,
                "title": "量化建议",
                "message": "建议补充具体数字"
            })
        return suggestions

    def _check_first_person(self, section_title, content):
        suggestions = []
        lines = content.split("\n")
        count = 0
        for line in lines:
            if line.strip().startswith(("我", "本人")):
                count += 1
        if count > 2:
            suggestions.append({
                "type": "info",
                "section": section_title,
                "title": "表述建议",
                "message": "建议减少第一人称使用"
            })
        return suggestions

    def _analyze_overall(self, resume_data):
        suggestions = []
        sections = resume_data.get("sections", {})
        visible_count = 0

        for key, sec in sections.items():
            if key == "_custom":
                continue
            if sec.get("content", ""):
                visible_count += 1

        custom = sections.get("_custom", [])
        for sec in custom:
            if sec.get("content", ""):
                visible_count += 1

        if visible_count < 4:
            suggestions.append({
                "type": "warning",
                "section": "整体",
                "title": "内容完整性",
                "message": f"已填写 {visible_count} 个板块"
            })

        total_chars = 0
        for key, sec in sections.items():
            if key == "_custom":
                continue
            total_chars += len(sec.get("content", ""))

        if total_chars < 200:
            suggestions.append({
                "type": "warning",
                "section": "整体",
                "title": "内容丰富度",
                "message": f"总字数较少（{total_chars}字）"
            })

        return suggestions

    def _get_section_name(self, key):
        from app.templates import SECTION_LABELS
        return SECTION_LABELS.get(key, key)
