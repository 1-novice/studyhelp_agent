import re
from typing import Dict, Any, List, Optional
from src.agents.plugin_manager import SubjectPluginInterface


class MathPlugin(SubjectPluginInterface):
    def get_plugin_id(self) -> str:
        return "math_plugin"

    def get_name(self) -> str:
        return "数学学科插件"

    def get_subject(self) -> str:
        return "数学"

    def get_version(self) -> str:
        return "1.1.0"

    def get_api_version(self) -> str:
        return "1.0"

    def get_supported_grades(self) -> list:
        return ["7年级", "8年级", "9年级", "高一", "高二", "高三"]

    def get_description(self) -> str:
        return "提供数学公式识别、评分规则、错误模式识别、知识点关联等初中数学专属能力"

    def get_author(self) -> str:
        return "StudyHelp Team"

    def get_dependencies(self) -> list:
        return []

    def parse_assistance(self, content: str) -> dict:
        corrections = []
        warnings = []
        formula_info = []

        latex_patterns = {
            r'\\frac\{([^}]+)\}\{([^}]+)\}': r'(\1)/(\2)',
            r'\\sqrt\{([^}]+)\}': r'sqrt(\1)',
            r'\^{2}': '^2',
            r'\^{3}': '^3',
            r'\\pi': 'π',
            r'\\theta': 'θ',
            r'\\alpha': 'α',
            r'\\beta': 'β',
            r'\\sin': 'sin',
            r'\\cos': 'cos',
            r'\\tan': 'tan',
            r'\\log': 'log',
            r'\\ln': 'ln',
            r'\\lim': 'lim',
            r'\\sum': 'Σ',
            r'\\int': '∫',
            r'\\infty': '∞',
        }

        for latex, display in latex_patterns.items():
            matches = re.findall(latex, content)
            if matches:
                for match in matches:
                    original = re.sub(latex, display, match if isinstance(match, str) else str(match))
                    corrections.append({
                        "type": "formula_conversion",
                        "original": str(match),
                        "corrected": original,
                        "reason": f"LaTeX公式转换为标准格式: {display}"
                    })
                    formula_info.append({
                        "formula_type": "algebraic",
                        "original_latex": str(match),
                        "converted_format": original
                    })

        ocr_errors = {
            r'\bv\b': 'v',
            r'\bu\b': 'u',
            r'\bw\b': 'w',
            r'0(?=[a-zA-Z])': 'o',
            r'1(?=[a-zA-Z])': 'l',
        }
        for pattern, correction in ocr_errors.items():
            if re.search(pattern, content):
                warnings.append({
                    "type": "ocr_warning",
                    "pattern": pattern,
                    "suggestion": f"注意: {pattern} 可能被误识别为 {correction}"
                })

        return {
            "corrections": corrections,
            "warnings": warnings,
            "formula_info": formula_info,
            "key_info_extracted": self._extract_key_info(content)
        }

    def _extract_key_info(self, content: str) -> dict:
        known_patterns = {
            r'(一元二次方程|二次方程)': '方程与函数',
            r'(因式分解|十字相乘法)': '因式分解',
            r'(三角形|相似|全等)': '几何',
            r'(sin|cos|tan|三角函数)': '三角函数',
            r'(概率|统计)': '概率统计',
        }

        topics = []
        for pattern, topic in known_patterns.items():
            if re.search(pattern, content):
                topics.append(topic)

        return {
            "detected_topics": topics,
            "content_type": self._classify_content(content)
        }

    def _classify_content(self, content: str) -> str:
        if re.search(r'证明|求证', content):
            return "证明题"
        elif re.search(r'计算|求', content):
            return "计算题"
        elif re.search(r'应用', content):
            return "应用题"
        elif re.search(r'选择|填空', content):
            return "客观题"
        return "未知类型"

    def get_scoring_rules(self) -> dict:
        return {
            "dimensions": {
                "准确性": {"weight": 0.4, "description": "答案正确性", "criteria": "最终结果是否正确"},
                "完整性": {"weight": 0.2, "description": "解题步骤完整性", "criteria": "步骤是否完整规范"},
                "规范性": {"weight": 0.15, "description": "格式规范", "criteria": "数学符号、格式是否规范"},
                "逻辑性": {"weight": 0.15, "description": "解题思路", "criteria": "解题方法是否正确"},
                "创新性": {"weight": 0.1, "description": "创新解法", "criteria": "是否有简便方法或创新解法"}
            },
            "question_type_rules": {
                "选择题": {
                    "total_score": 2.0,
                    "step_score": False,
                    "criteria": "答案正确即得分"
                },
                "填空题": {
                    "total_score": 3.0,
                    "step_score": False,
                    "criteria": "最终答案正确即得分"
                },
                "计算题": {
                    "total_score": 8.0,
                    "step_score": True,
                    "step_ratio": 0.6,
                    "result_ratio": 0.4,
                    "criteria": "步骤正确得60%，结果正确得40%"
                },
                "证明题": {
                    "total_score": 10.0,
                    "step_score": True,
                    "step_ratio": 0.7,
                    "result_ratio": 0.3,
                    "criteria": "证明过程严谨得70%，结论正确得30%"
                },
                "应用题": {
                    "total_score": 10.0,
                    "step_score": True,
                    "step_ratio": 0.5,
                    "result_ratio": 0.3,
                    "model_ratio": 0.2,
                    "criteria": "建模20%，步骤30%，结果30%"
                }
            },
            "partial_credit": True,
            "step_scoring": True,
            "error_penalty": {
                "careless": 0.0,
                "concept": 0.0,
                "method": 0.0
            }
        }

    def get_error_patterns(self) -> dict:
        return {
            "概念混淆": {
                "patterns": [
                    (r"正比例.*反比例", "正比例与反比例函数概念混淆"),
                    (r"相似.*全等", "相似三角形与全等三角形概念混淆"),
                    (r"方差.*标准差", "方差与标准差概念混淆"),
                    (r"分数.*小数", "分数与小数的意义混淆"),
                ],
                "suggestion": "复习相关数学概念，理解本质区别"
            },
            "计算粗心": {
                "patterns": [
                    (r"[\+\-]\s*[\+\-]", "符号运算错误"),
                    (r"\d+\s*=\s*\d+", "等式两边同时变化错误"),
                    (r"\d+x\s*=\s*(\d+).*x\s*=\s*\d+", "移项变号错误"),
                    (r"\d+\s*\d+\s*=\s*\d+", "算术计算错误"),
                ],
                "suggestion": "仔细审题，圈画关键词，验算每一步"
            },
            "方法错误": {
                "patterns": [
                    (r"一元二次方程.*配方法", "配方法使用不当"),
                    (r"三角形.*面积.*底.*高", "三角形面积公式使用错误"),
                    (r"函数.*图像.*点.*坐标", "函数图像与坐标关系错误"),
                ],
                "suggestion": "学习正确的解题方法，理解公式定理的适用条件"
            },
            "逻辑错误": {
                "patterns": [
                    (r"因为.*所以.*因为", "循环论证"),
                    (r"所以.*因为", "因果关系倒置"),
                    (r"若.*则.*若.*则", "充分必要条件混淆"),
                ],
                "suggestion": "理清证明思路，注意逻辑推导的严密性"
            }
        }

    def analyze_error(self, student_answer: str, correct_answer: str, question_content: str) -> dict:
        error_type = None
        confidence = 0.0
        suggestion = ""

        patterns = self.get_error_patterns()

        for error_cat, error_info in patterns.items():
            for pattern, description in error_info["patterns"]:
                if re.search(pattern, question_content + student_answer):
                    error_type = error_cat
                    confidence = 0.8
                    suggestion = error_info["suggestion"]
                    break

        if not error_type:
            if len(student_answer) != len(correct_answer):
                error_type = "计算粗心"
                suggestion = "答案位数或格式可能有误，请仔细检查"
                confidence = 0.6
            elif any(c in student_answer for c in ['+', '-']) and student_answer.count('=') == correct_answer.count('='):
                error_type = "计算粗心"
                suggestion = "计算过程可能出错，建议重新演算"
                confidence = 0.7

        return {
            "error_type": error_type or "未知错误",
            "confidence": confidence,
            "suggestion": suggestion,
            "related_knowledge": self._get_related_knowledge(question_content)
        }

    def _get_related_knowledge(self, content: str) -> List[str]:
        knowledge_map = {
            "一元二次方程": ["求根公式", "根的判别式", "韦达定理", "因式分解法"],
            "相似三角形": ["比例线段", "对应边", "对应角", "相似比"],
            "函数": ["函数图像", "一次函数", "二次函数", "反比例函数"],
            "概率": ["概率计算", "树状图", "列表法", "频率与概率"],
            "三角函数": ["正弦", "余弦", "正切", "特殊角三角函数值"],
        }

        related = []
        for topic, knowledges in knowledge_map.items():
            if topic in content:
                related.extend(knowledges)

        return list(set(related))[:5]

    def get_feedback_templates(self) -> dict:
        return {
            "encouragement": [
                "做得好！继续保持良好的学习状态！",
                "思路清晰，解题步骤规范，继续加油！",
                "计算准确，格式规范，表现很棒！",
                "这次作业有明显进步，继续保持！"
            ],
            "strengths_templates": [
                "解题思路清晰，方法选择得当",
                "计算仔细准确，格式规范整洁",
                "能够举一反三，运用多种方法解题",
                "步骤完整，逻辑严密，表达清晰"
            ],
            "error_feedback": {
                "概念混淆": {
                    "comment": "这道题涉及的概念需要再加强理解",
                    "suggestion": "建议复习课本相关定义，可以通过具体例子加深理解",
                    "example": "例如：正比例函数y=kx(k≠0)，当k>0时图像在一三象限"
                },
                "计算粗心": {
                    "comment": "这道题的方法是对的，但计算过程中出现了小错误",
                    "suggestion": "建议圈画关键词，完成后验算每一步",
                    "check_points": ["符号是否正确", "移项是否变号", "计算是否准确"]
                },
                "方法错误": {
                    "comment": "这道题需要使用更合适的方法来解答",
                    "suggestion": "建议复习相关解题方法，理解公式的适用条件",
                    "method_guide": "先审题判断题型，再选择对应的解题方法"
                },
                "逻辑错误": {
                    "comment": "证明过程的逻辑需要更加严密",
                    "suggestion": "理清已知条件和结论，一步一步推导",
                    "structure": "假设→推理→结论，确保每一步都有依据"
                }
            },
            "topic_enhancement": {
                "一元二次方程": ["求根公式x=(-b±√(b²-4ac))/2a", "因式分解法：(x-x1)(x-x2)=0", "配方法：变形为(x-h)²=k形式"],
                "相似三角形": ["找对应边成比例", "对应角相等", "相似比等于周长比"],
                "函数": ["确定函数类型", "找关键点坐标", "画图像验证"]
            },
            "practice_recommendations": {
                "基础": ["同类题型练习10道", "公式默写巩固"],
                "进阶": ["综合应用题练习", "一题多解训练"],
                "挑战": ["压轴题突破", "竞赛题拓展"]
            }
        }

    def get_knowledge_graph(self) -> dict:
        return {
            "nodes": [
                {"id": "algebra_7", "label": "七年级代数", "level": 1, "topics": ["有理数", "整式", "一元一次方程"]},
                {"id": "algebra_8", "label": "八年级代数", "level": 1, "topics": ["二元一次方程组", "一次函数", "一元二次方程"]},
                {"id": "algebra_9", "label": "九年级代数", "level": 1, "topics": ["反比例函数", "二次函数", "三角函数"]},
                {"id": "geometry_7", "label": "七年级几何", "level": 1, "topics": ["相交线与平行线", "三角形"]},
                {"id": "geometry_8", "label": "八年级几何", "level": 1, "topics": ["全等三角形", "轴对称", "勾股定理"]},
                {"id": "geometry_9", "label": "九年级几何", "level": 1, "topics": ["相似三角形", "圆", "投影与视图"]},
                {"id": "probability", "label": "概率与统计", "level": 2, "topics": ["概率初步", "数据分析"]},
                {"id": "calculus_h", "label": "高中导数", "level": 2, "topics": ["导数", "导数应用"]},
            ],
            "edges": [
                {"from": "algebra_7", "to": "algebra_8", "relation": "基础"},
                {"from": "algebra_8", "to": "algebra_9", "relation": "基础"},
                {"from": "geometry_7", "to": "geometry_8", "relation": "基础"},
                {"from": "geometry_8", "to": "geometry_9", "relation": "基础"},
                {"from": "algebra_8", "to": "probability", "relation": "应用"},
                {"from": "algebra_9", "to": "calculus_h", "relation": "进阶"},
            ],
            "knowledge_points": {
                "一元二次方程": {
                    "grade": "八年级",
                    "prerequisites": ["整式运算", "因式分解"],
                    "related_topics": ["二次函数", "韦达定理"],
                    "common_errors": ["判别式计算错误", "公式混淆", "符号错误"]
                },
                "相似三角形": {
                    "grade": "九年级",
                    "prerequisites": ["全等三角形", "比例线段"],
                    "related_topics": ["圆幂定理", "三角函数"],
                    "common_errors": ["对应边找错", "比例列错"]
                },
                "二次函数": {
                    "grade": "九年级",
                    "prerequisites": ["一次函数", "一元二次方程"],
                    "related_topics": ["图像变换", "最值问题"],
                    "common_errors": ["顶点坐标错误", "开口方向错误"]
                }
            }
        }

    def get_solving_methods(self) -> dict:
        return {
            "一元二次方程": {
                "因式分解法": {
                    "适用条件": "方程左边可以分解为两个一次因式",
                    "步骤": ["移项", "提取公因式", "十字相乘法分解", "令每个因式为0", "求解"],
                    "example": "x²-5x+6=0 → (x-2)(x-3)=0 → x=2或x=3"
                },
                "求根公式法": {
                    "适用条件": "通用，特别适用于因式分解困难的情况",
                    "步骤": ["确定a,b,c", "计算判别式Δ", "计算-b±√Δ", "写出解"],
                    "formula": "x = (-b ± √(b²-4ac)) / 2a"
                },
                "配方法": {
                    "适用条件": "需要推导或化简为顶点式时",
                    "步骤": ["移项", "两边除以a", "配方", "开方", "求解"],
                    "example": "x²-4x-5=0 → (x-2)²=9 → x-2=±3 → x=5或x=-1"
                }
            },
            "相似三角形": {
                "找对应边": {
                    "方法": "从对应角入手，有相等角所对的边是对应边",
                    "技巧": ["先找相等角", "再确定对应边", "最后列比例"]
                },
                "常见模型": ["A字型", "8字型", "射影定理", "一线三等角"]
            }
        }

    def validate(self) -> dict:
        return {"valid": True}

    def initialize(self) -> bool:
        return True

    def cleanup(self) -> None:
        pass
