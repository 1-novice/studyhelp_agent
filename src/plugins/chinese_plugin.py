import re
from typing import Dict, Any, List, Optional
from src.agents.plugin_manager import SubjectPluginInterface


class ChinesePlugin(SubjectPluginInterface):
    def get_plugin_id(self) -> str:
        return "chinese_plugin"

    def get_name(self) -> str:
        return "语文学科插件"

    def get_subject(self) -> str:
        return "语文"

    def get_version(self) -> str:
        return "1.1.0"

    def get_api_version(self) -> str:
        return "1.0"

    def get_supported_grades(self) -> list:
        return ["3年级", "4年级", "5年级", "6年级", "7年级", "8年级", "9年级"]

    def get_description(self) -> str:
        return "提供汉字识别、作文评分、病句修改、古诗词鉴赏等语文专属能力"

    def get_author(self) -> str:
        return "StudyHelp Team"

    def get_dependencies(self) -> list:
        return []

    def parse_assistance(self, content: str) -> dict:
        corrections = []
        warnings = []

        corrections.extend(self._check_typos(content))
        corrections.extend(self._check_punctuation(content))
        warnings.extend(self._check_writing_format(content))

        return {
            "corrections": corrections,
            "warnings": warnings,
            "key_info_extracted": self._extract_chinese_key_info(content)
        }

    def _check_typos(self, content: str) -> List[dict]:
        common_typos = {
            r"做\s*用": "作用",
            r"既\s*然": "既然",
            r"即\s*然": "既然",
            r"象\s*限": "象限",
            r"形\s*成": "形成",
            r"再\s*次": "再次",
            r"高\s*梁": "高粱",
            r"帐\s*蓬": "帐篷",
            r"悬\s*掉": "悬掉",
            r"尊\守": "遵守",
            r"岁\s*月": "岁月",
            r"厉\s*害": "厉害",
        }

        corrections = []
        for pattern, correction in common_typos.items():
            matches = re.finditer(pattern, content)
            for match in matches:
                corrections.append({
                    "type": "typo",
                    "original": match.group(),
                    "corrected": correction,
                    "position": match.start(),
                    "reason": f"常见错别字：'{match.group()}'应改为'{correction}'"
                })

        return corrections

    def _check_punctuation(self, content: str) -> List[dict]:
        corrections = []
        punctuation_errors = [
            (r"，\s*，", "，", "连续逗号"),
            (r"。\s*。", "。", "连续句号"),
            (r"！\s*！", "！", "连续感叹号"),
            (r"？\s*？", "？", "连续问号"),
            (r"、\s*、", "、", "连续顿号"),
        ]

        for pattern, correction, desc in punctuation_errors:
            if re.search(pattern, content):
                corrections.append({
                    "type": "punctuation",
                    "original": re.search(pattern, content).group(),
                    "corrected": correction,
                    "reason": f"标点错误：{desc}"
                })

        return corrections

    def _check_writing_format(self, content: str) -> List[dict]:
        warnings = []
        lines = content.split('\n')

        for i, line in enumerate(lines):
            if len(line) > 50 and i < len(lines) - 1:
                warnings.append({
                    "type": "format_warning",
                    "position": i,
                    "suggestion": f"第{i+1}行过长（{len(line)}字），建议分段"
                })

            if re.search(r'[a-zA-Z0-9]', line) and len(line) < 20:
                warnings.append({
                    "type": "english_mixing",
                    "position": i,
                    "suggestion": f"第{i+1}行混合中英文，建议统一"
                })

        return warnings

    def _extract_chinese_key_info(self, content: str) -> dict:
        return {
            "text_type": self._classify_chinese_content(content),
            "detected_features": self._detect_features(content)
        }

    def _classify_chinese_content(self, content: str) -> str:
        if re.search(r'作文|写一篇|仿写', content):
            return "作文"
        elif re.search(r'阅读理解|短文', content):
            return "阅读理解"
        elif re.search(r'古诗|默写|填空', content):
            return "古诗词默写"
        elif re.search(r'文言文|古文', content):
            return "文言文"
        elif re.search(r'病句|修改', content):
            return "病句修改"
        return "其他"

    def _detect_features(self, content: str) -> List[str]:
        features = []
        if re.search(r'妈妈|父亲|老师|朋友', content):
            features.append("情感类记叙文")
        if re.search(r'春天|夏天|秋天|冬天|季节', content):
            features.append("写景类")
        if re.search(r'议论文|论点|论据', content):
            features.append("议论文")
        if re.search(r'说明文|介绍', content):
            features.append("说明文")
        return features

    def get_scoring_rules(self) -> dict:
        return {
            "dimensions": {
                "准确性": {"weight": 0.25, "description": "答案正确性", "criteria": "内容是否准确"},
                "完整性": {"weight": 0.25, "description": "要点完整性", "criteria": "要点是否齐全"},
                "规范性": {"weight": 0.2, "description": "格式规范", "criteria": "书写格式规范"},
                "表达力": {"weight": 0.2, "description": "语言表达", "criteria": "语言流畅程度"},
                "创新性": {"weight": 0.1, "description": "创新亮点", "criteria": "是否有独特见解"}
            },
            "question_type_rules": {
                "选择题": {
                    "total_score": 2.0,
                    "criteria": "答案正确即得分"
                },
                "填空题": {
                    "total_score": 3.0,
                    "criteria": "字词准确即得分"
                },
                "阅读理解": {
                    "total_score": 15.0,
                    "step_score": True,
                    "content_score": 0.6,
                    "expression_score": 0.4,
                    "criteria": "内容要点60%，表达40%"
                },
                "文言文": {
                    "total_score": 10.0,
                    "translation_score": 0.5,
                    "interpretation_score": 0.5,
                    "criteria": "翻译50%，理解50%"
                },
                "古诗词默写": {
                    "total_score": 5.0,
                    "criteria": "字形完全正确即得分"
                },
                "作文": {
                    "total_score": 40.0,
                    "content_score": 0.35,
                    "structure_score": 0.2,
                    "language_score": 0.25,
                    "expression_score": 0.2,
                    "criteria": "内容35%，结构20%，语言25%，表达20%"
                }
            },
            "essay_scoring": {
                "dimensions": {
                    "内容": {"weight": 0.35, "description": "主题明确，内容充实"},
                    "结构": {"weight": 0.2, "description": "层次清晰，条理分明"},
                    "语言": {"weight": 0.25, "description": "流畅优美，用词准确"},
                    "情感": {"weight": 0.2, "description": "情感真挚，表达自然"}
                },
                "bonus": {
                    "创新的": 2,
                    "真情实感": 2,
                    "细节描写": 1
                }
            },
            "typo_penalty": {
                "错别字": -1,
                "标点错误": -0.5,
                "病句": -1
            }
        }

    def get_error_patterns(self) -> dict:
        return {
            "错别字": {
                "patterns": [
                    (r"状\s*元", "状元", "状-状（形状），元-元（第一）"),
                    (r"既\s*然", "既然", "既-即（即使）混淆"),
                    (r"买\s*菜", "买菜", "买-卖混淆"),
                    (r"历\s*害", "厉害", "历-厉（厉害）"),
                ],
                "suggestion": "注意汉字的正确书写，建议查字典确认"
            },
            "病句": {
                "patterns": [
                    (r".*通过.*使.*", "滥用'通过...使'导致主语缺失", "删去'通过'或'使'"),
                    (r".*因为.*所以.*因为.*", "重复使用'因为...所以'", "保留一个因为...所以"),
                    (r".*对于.*问题.*对于.*", "介词'对于'重复使用", "删去一个'对于'"),
                    (r".*是.*的原因.*", "'是'和'原因'重复", "改为'是因为'或'原因是'"),
                    (r".*有没有.*是不是.*", "两面词使用不当", "检查两面词搭配"),
                    (r".*不但.*而且.*不但.*", "关联词位置错误", "调整'不但'的位置"),
                ],
                "types": {
                    "成分残缺": ["主语残缺", "谓语残缺", "宾语残缺"],
                    "成分赘余": ["主语多余", "谓语多余", "宾语多余"],
                    "搭配不当": ["主谓搭配不当", "动宾搭配不当", "修饰语与中心语搭配不当"],
                    "语序不当": ["多项定语语序不当", "多项状语语序不当"],
                    "结构混乱": ["句式杂糅", "中途易辙"]
                }
            },
            "标点错误": {
                "patterns": [
                    (r"[\"\"]", "引号使用错误", "引号成对使用"),
                    (r"[\'\'\']", "单引号使用错误", "单引号用于引号内"),
                    (r"。\s*，", "句号逗号连用", "根据语气选择其一"),
                ]
            },
            "阅读理解要点遗漏": {
                "patterns": [
                    (r"概括.*段意", "段落大意概括不全", "抓住每段重点句"),
                    (r"中心思想", "中心思想归纳不全", "从标题、开头、结尾综合分析"),
                    (r"含义深刻的句子", "理解表面，未深入", "联系上下文和背景"),
                ]
            }
        }

    def analyze_error(self, student_answer: str, correct_answer: str, question_type: str) -> dict:
        error_type = None
        confidence = 0.0
        suggestion = ""

        if question_type == "古诗词默写":
            if len(student_answer) != len(correct_answer):
                error_type = "错别字"
                suggestion = "字数不符，注意诗句中每个字的书写"
                confidence = 0.8
            else:
                for i, (s, c) in enumerate(zip(student_answer, correct_answer)):
                    if s != c:
                        error_type = "错别字"
                        suggestion = f"第{i+1}个字书写错误，应为'{c}'"
                        confidence = 0.9
                        break

        elif question_type == "病句修改":
            patterns = self.get_error_patterns()["病句"]["patterns"]
            for pattern, desc, fix in patterns:
                if re.search(pattern, student_answer):
                    error_type = "病句"
                    suggestion = f"{desc}，修改建议：{fix}"
                    confidence = 0.8
                    break

        elif question_type in ["阅读理解", "作文"]:
            if "错别字" in student_answer or "别字" in student_answer:
                error_type = "错别字"
                suggestion = "注意汉字的正确书写"
                confidence = 0.7

        return {
            "error_type": error_type or "其他错误",
            "confidence": confidence,
            "suggestion": suggestion,
            "related_knowledge": self._get_related_chinese_knowledge(question_type)
        }

    def _get_related_chinese_knowledge(self, question_type: str) -> List[str]:
        knowledge_map = {
            "作文": ["记叙文写作", "议论文写作", "说明文写作", "描写方法", "叙事技巧"],
            "阅读理解": ["概括段意", "理解句子含义", "提取中心思想", "修辞手法"],
            "古诗词默写": ["古诗词背诵", "字形书写", "诗意理解"],
            "文言文": ["文言实词", "文言虚词", "句式结构", "翻译技巧"],
            "病句修改": ["成分搭配", "语序调整", "关联词使用", "标点符号"]
        }
        return knowledge_map.get(question_type, [])

    def get_feedback_templates(self) -> dict:
        return {
            "encouragement": [
                "写得真好，继续保持！",
                "语言优美，表达流畅！",
                "情感真挚，感动人心！",
                "进步很大，继续加油！"
            ],
            "strengths_templates": {
                "作文": [
                    "立意新颖，主题突出",
                    "结构完整，层次分明",
                    "语言生动，用词准确",
                    "情感真挚，引人共鸣",
                    "描写细腻，画面感强"
                ],
                "阅读理解": [
                    "理解准确，要点齐全",
                    "表达清晰，条理分明",
                    "概括能力很强"
                ],
                "古诗词": [
                    "背诵流利，字形正确",
                    "理解到位，默写准确"
                ]
            },
            "error_feedback": {
                "错别字": {
                    "comment": "这篇作业中存在一些错别字，需要注意",
                    "suggestion": "建议使用字典查阅不确定的字，也可以请家长帮忙检查",
                    "common_mistakes": [
                        "状-状（形状），要注意区分",
                        "既-即（即使/既然），根据语境选择",
                        "买-卖（买卖），注意方向"
                    ]
                },
                "病句": {
                    "comment": "句子存在语法问题，需要修改",
                    "suggestion": "检查句子成分是否完整，词语搭配是否恰当",
                    "modification_methods": [
                        "成分残缺要补充",
                        "成分赘余要删除",
                        "搭配不当要调整",
                        "语序不当要互换"
                    ]
                },
                "标点错误": {
                    "comment": "标点符号使用有误",
                    "suggestion": "注意各种标点的使用场合，句号用在句子结尾"
                },
                "要点遗漏": {
                    "comment": "回答不够完整，遗漏了一些要点",
                    "suggestion": "仔细审题，找准题目要求的所有要点"
                },
                "结构混乱": {
                    "comment": "文章结构需要调整",
                    "suggestion": "按照'总-分-总'或'起因-经过-结果'的结构组织文章"
                }
            },
            "essay_guidance": {
                "记叙文": {
                    "structure": "开头（点题）-中间（叙事）-结尾（升华）",
                    "techniques": ["细节描写", "心理描写", "环境描写", "首尾呼应"],
                    "common_topics": ["亲情", "友情", "师生情", "成长感悟"]
                },
                "写景文": {
                    "structure": "移步换景/定点观察-按照顺序描写",
                    "techniques": ["动态静态描写", "比喻拟人", "色彩描写", "感官描写"],
                    "approach": ["先整体后局部", "突出特点", "寓情于景"]
                },
                "议论文": {
                    "structure": "引论-本论-结论",
                    "elements": ["提出论点", "摆出论据", "进行论证", "总结观点"],
                    "skills": ["举例论证", "道理论证", "对比论证", "比喻论证"]
                }
            },
            "poetry_guidance": {
                "背诵技巧": ["理解诗意", "把握节奏", "想象画面", "反复诵读"],
                "常见意象": ["月亮-思乡", "梅花-高洁", "菊花-隐逸", "柳树-离别"],
                "感情基调": ["思乡", "爱国", "田园", "送别", "怀古"]
            }
        }

    def get_knowledge_graph(self) -> dict:
        return {
            "nodes": [
                {"id": "reading_7", "label": "七年级阅读", "level": 1, "topics": ["记叙文阅读", "说明文阅读"]},
                {"id": "reading_8", "label": "八年级阅读", "level": 1, "topics": ["议论文阅读", "小说阅读"]},
                {"id": "reading_9", "label": "九年级阅读", "level": 1, "topics": ["散文阅读", "文言文阅读"]},
                {"id": "writing_7", "label": "七年级写作", "level": 1, "topics": ["记叙文", "应用文"]},
                {"id": "writing_8", "label": "八年级写作", "level": 1, "topics": ["说明文", "议论文入门"]},
                {"id": "writing_9", "label": "九年级写作", "level": 1, "topics": ["议论文", "话题作文"]},
                {"id": "poetry", "label": "古诗词", "level": 2, "topics": ["古诗默写", "诗意理解", "鉴赏技巧"]},
                {"id": "classical", "label": "文言文", "level": 2, "topics": ["实词", "虚词", "句式", "翻译"]},
            ],
            "edges": [
                {"from": "reading_7", "to": "reading_8", "relation": "基础"},
                {"from": "reading_8", "to": "reading_9", "relation": "进阶"},
                {"from": "writing_7", "to": "writing_8", "relation": "基础"},
                {"from": "writing_8", "to": "writing_9", "relation": "进阶"},
                {"from": "poetry", "to": "classical", "relation": "关联"},
            ],
            "knowledge_points": {
                "修辞手法": {
                    "types": ["比喻", "拟人", "夸张", "排比", "对偶", "反复", "设问", "反问"],
                    "usage": "生动形象，增强语气"
                },
                "描写方法": {
                    "人物": ["语言描写", "动作描写", "心理描写", "外貌描写", "神态描写"],
                    "环境": ["自然环境", "社会环境", "静态描写", "动态描写"]
                },
                "论证方法": {
                    "types": ["举例论证", "道理论证", "对比论证", "比喻论证", "引用论证"],
                    "usage": "有力证明论点"
                }
            }
        }

    def get_essay_writing_tips(self) -> dict:
        return {
            "structure_templates": {
                "记叙文": {
                    "开头": ["开门见山", "设置悬念", "回忆导入", "景物描写开头"],
                    "中间": ["详细叙述事件", "运用描写手法", "突出重点细节"],
                    "结尾": ["总结深化", "首尾呼应", "议论抒情", "留白结尾"]
                },
                "说明文": {
                    "开头": ["定义引入", "数据引入", "问题引入", "现象引入"],
                    "中间": ["按照逻辑顺序", "运用说明方法", "条理清晰"],
                    "结尾": ["总结概括", "提出希望或建议"]
                },
                "议论文": {
                    "引论": ["提出论点", "摆出现象"],
                    "本论": ["正面论证", "反面论证", "联系实际"],
                    "结论": ["总结论点", "发出号召"]
                }
            },
            "language_improvement": {
                "vocabulary": ["准确用词", "避免重复", "善用成语", "引用名言"],
                "sentence": ["长短句结合", "善用修辞", "句式多变", "描写具体"],
                "paragraph": ["段落分明", "过渡自然", "衔接紧密"]
            },
            "common_problems": {
                "内容空洞": "缺乏具体事例和细节描写",
                "条理不清": "没有按照一定顺序组织材料",
                "语言平淡": "缺少修辞手法和生动表达",
                "中心不明": "没有明确的写作目的或主题"
            }
        }

    def validate(self) -> dict:
        return {"valid": True}

    def initialize(self) -> bool:
        return True

    def cleanup(self) -> None:
        pass
