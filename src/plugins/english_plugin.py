import re
from typing import Dict, Any, List, Optional
from src.agents.plugin_manager import SubjectPluginInterface


class EnglishPlugin(SubjectPluginInterface):
    def get_plugin_id(self) -> str:
        return "english_plugin"

    def get_name(self) -> str:
        return "英语学科插件"

    def get_subject(self) -> str:
        return "英语"

    def get_version(self) -> str:
        return "1.2.0"

    def get_api_version(self) -> str:
        return "1.0"

    def get_supported_grades(self) -> list:
        return ["3年级", "4年级", "5年级", "6年级", "7年级", "8年级", "9年级"]

    def get_description(self) -> str:
        return "提供英语语法检查、词汇辨析、阅读理解、写作评分等英语专属能力"

    def get_author(self) -> str:
        return "StudyHelp Team"

    def get_dependencies(self) -> list:
        return []

    def parse_assistance(self, content: str) -> dict:
        corrections = []
        suggestions = []

        corrections.extend(self._check_spelling(content))
        corrections.extend(self._check_grammar(content))
        suggestions.extend(self._check_writing_style(content))

        return {
            "corrections": corrections,
            "suggestions": suggestions,
            "key_info_extracted": self._extract_english_key_info(content)
        }

    def _check_spelling(self, content: str) -> List[dict]:
        common_mistakes = {
            r"\brecieve\b": "receive",
            r"\bbelive\b": "believe",
            r"\bacheive\b": "achieve",
            r"\boccured\b": "occurred",
            r"\bseperate\b": "separate",
            r"\bpardigon\b": "paradigm",
            r"\bdefinately\b": "definitely",
            r"\buntill\b": "until",
            r"\bnowdays\b": "nowadays",
            r"\brealy\b": "really",
            r"\bgoverment\b": "government",
            r"\bwich\b": "which",
            r"\bteh\b": "the",
            r"\badn\b": "and",
            r"\btaht\b": "that",
            r"\bwihch\b": "which",
            r"\bhwne\b": "when",
            r"\bthnig\b": "thing",
            r"\bprogam\b": "program",
            r"\benivornment\b": "environment",
        }

        corrections = []
        for pattern, correction in common_mistakes.items():
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                corrections.append({
                    "type": "spelling",
                    "original": match.group(),
                    "corrected": correction,
                    "position": match.start(),
                    "reason": f"常见拼写错误：'{match.group()}'应为'{correction}'"
                })

        return corrections

    def _check_grammar(self, content: str) -> List[dict]:
        corrections = []

        grammar_patterns = [
            (r"\bI\s+am\b", "I am", "主谓一致正确"),
            (r"\bhe\s+she\s+it\b", "he/she/it", "第三人称单数检查"),
            (r"\b(a\s+|an\s+)[\w]{1,2}\b", r"\1", "a/an选择"),
            (r"\bshe\s+isn't\b", "she isn't", "缩写形式"),
            (r"\bthey\s+is\b", "they are", "复数主语"),
            (r"\bI\s+was\b(?!.*\bplaying\b|\bgoing\b|\bdoing\b)", "I was", "过去式使用"),
            (r"\bdoes\s+she\s+has\b", "does she have", "助动词使用"),
            (r"\bcan't\s+able\b", "can't", "情态动词冗余"),
        ]

        for pattern, correction, desc in grammar_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                corrections.append({
                    "type": "grammar",
                    "pattern": pattern,
                    "reason": desc
                })

        return corrections

    def _check_writing_style(self, content: str) -> List[dict]:
        suggestions = []
        words = content.lower().split()

        if len(words) > 10:
            sentence_starts = [words[i] for i in range(1, len(words)) if words[i-1].endswith('.')]
            unique_starts = set(sentence_starts)

            if len(unique_starts) < 3 and len(sentence_starts) > 5:
                suggestions.append({
                    "type": "style",
                    "issue": "句子开头重复",
                    "suggestion": "尝试使用不同的句子开头方式，增加文章多样性"
                })

        weak_words = ["very", "really", "quite", "pretty", "thing", "stuff"]
        for word in weak_words:
            if words.count(word) > 3:
                suggestions.append({
                    "type": "style",
                    "issue": f"使用过多'{word}'",
                    "suggestion": f"考虑用更精确的词汇替代'{word}'"
                })

        return suggestions

    def _extract_english_key_info(self, content: str) -> dict:
        return {
            "text_type": self._classify_english_content(content),
            "detected_features": self._detect_features(content),
            "difficulty_level": self._estimate_difficulty(content)
        }

    def _classify_english_content(self, content: str) -> str:
        if re.search(r'\b(article|essay|report|composition)\b', content, re.IGNORECASE):
            return "写作"
        elif re.search(r'\b(reading|passage|text)\b', content, re.IGNORECASE):
            return "阅读理解"
        elif re.search(r'\b(listen|listening)\b', content, re.IGNORECASE):
            return "听力"
        elif re.search(r'\b(cloze|gap|fill)\b', content, re.IGNORECASE):
            return "完形填空"
        elif re.search(r'\b(translate|translation)\b', content, re.IGNORECASE):
            return "翻译"
        elif re.search(r'\b(conjugate|tense|grammar)\b', content, re.IGNORECASE):
            return "语法"
        return "其他"

    def _detect_features(self, content: str) -> List[str]:
        features = []
        if re.search(r'\b(first|second|third|finally|in conclusion)\b', content, re.IGNORECASE):
            features.append("序列连接词")
        if re.search(r'\b(however|therefore|moreover|furthermore)\b', content, re.IGNORECASE):
            features.append("高级连接词")
        if re.search(r'\bI\s+(believe|think|feel|argue)\b', content, re.IGNORECASE):
            features.append("第一人称观点表达")
        if re.search(r'\b(in my opinion|from my perspective)\b', content, re.IGNORECASE):
            features.append("正式观点表达")
        return features

    def _estimate_difficulty(self, content: str) -> str:
        advanced_words = ["phenomenon", "paradigm", "comprehensive", "fundamentally", "subsequently"]
        intermediate_words = ["although", "however", "therefore", "consequently", "nevertheless"]

        advanced_count = sum(1 for w in advanced_words if w.lower() in content.lower())
        intermediate_count = sum(1 for w in intermediate_words if w.lower() in content.lower())

        if advanced_count >= 2:
            return "高级"
        elif intermediate_count >= 2:
            return "中级"
        return "基础"

    def get_scoring_rules(self) -> dict:
        return {
            "dimensions": {
                "准确性": {"weight": 0.35, "description": "语法和拼写正确性"},
                "完整性": {"weight": 0.2, "description": "答案完整性"},
                "规范性": {"weight": 0.2, "description": "格式规范"},
                "表达力": {"weight": 0.25, "description": "表达流畅度"}
            },
            "question_type_rules": {
                "选择题": {
                    "total_score": 2.0,
                    "criteria": "答案正确即得分"
                },
                "填空题": {
                    "total_score": 2.0,
                    "criteria": "拼写正确即得分"
                },
                "阅读理解": {
                    "total_score": 15.0,
                    "step_score": True,
                    "content_score": 0.7,
                    "expression_score": 0.3,
                    "criteria": "内容70%，表达30%"
                },
                "完形填空": {
                    "total_score": 10.0,
                    "criteria": "上下文理解与词汇运用"
                },
                "写作": {
                    "total_score": 20.0,
                    "content_score": 0.3,
                    "structure_score": 0.2,
                    "vocabulary_score": 0.25,
                    "grammar_score": 0.25,
                    "criteria": "内容30%，结构20%，词汇25%，语法25%"
                },
                "翻译": {
                    "total_score": 10.0,
                    "accuracy_score": 0.6,
                    "fluency_score": 0.4,
                    "criteria": "准确60%，流畅40%"
                }
            },
            "grammar_check": True,
            "spelling_check": True,
            "vocabulary_check": True,
            "typo_penalty": {
                "spelling": -0.5,
                "grammar": -1.0,
                "tense": -1.0
            }
        }

    def get_error_patterns(self) -> dict:
        return {
            "拼写错误": {
                "patterns": [
                    (r"recieve", "receive", "i before e"),
                    (r"belive", "believe", "i before e"),
                    (r"seperate", "separate", "-perate"),
                    (r"occured", "occurred", "双写r"),
                    (r"definately", "definitely", "a还是e"),
                ],
                "suggestion": "注意常见拼写规则和特殊记忆"
            },
            "语法错误": {
                "tense": {
                    "patterns": [
                        (r"\bI\s+goed\b", "I went", "一般过去时"),
                        (r"\bhe\s+goes\b(?!\s+to\s+\w+\s+every)", "he goes", "一般现在时第三人称"),
                        (r"\bthey\s+has\b", "they have", "复数主语"),
                    ],
                    "types": ["时态错误", "主谓不一致", "虚拟语气错误"]
                },
                "article": {
                    "patterns": [
                        (r"\ban\s+[\w]{1,2}\b(?<![aeiouAEIOU])", "a", "a/an选择"),
                        (r"\ba\s+[\w]*[aeiouAEIOU][\w]*\b(?<![aeiouAEIOU])", "an", "a/an选择"),
                    ],
                    "types": ["冠词遗漏", "冠词冗余", "a/an混淆"]
                },
                "preposition": {
                    "patterns": [
                        (r"\blisten\s+\w+", "listen to", "listen搭配to"),
                        (r"\bwait\s+me\b", "wait for me", "wait搭配for"),
                        (r"\bgo\s+school\b", "go to school", "go to固定搭配"),
                    ],
                    "types": ["介词遗漏", "介词冗余", "介词选择错误"]
                }
            },
            "词汇错误": {
                "confusion": [
                    (r"\beffect/affect", "effect=名词, affect=动词"),
                    (r"\blose/loose", "lose=丢失, loose=松散的"),
                    (r"\bthan/then", "than=比, then=然后"),
                    (r"\btheir/there/they're", "their=他们的, there=那里, they're=他们是"),
                    (r"\byour/you're", "your=你的, you're=你是"),
                    (r"\bits/it's", "its=它的, it's=它是"),
                    (r"\bpast/pass", "past=过去, pass=通过"),
                    (r"\bquiet/quite", "quiet=安静的, quite=相当"),
                ],
                "word_choice": [
                    "使用更精确的词汇替代常见泛泛词汇",
                    "注意名词可数与不可数",
                    "注意动词及物与不及物"
                ]
            },
            "句型错误": {
                "patterns": [
                    (r"\bdoesn't\s+she\s+has\b", "doesn't she have", "助动词后接动词原形"),
                    (r"\bcan\s+able\b", "can", "can本身就是情态动词"),
                    (r"\bI\s+don't\s+think\s+not\b", "I don't think so", "否定转移"),
                ]
            }
        }

    def analyze_error(self, student_answer: str, correct_answer: str, question_type: str) -> dict:
        error_type = None
        confidence = 0.0
        suggestion = ""

        if question_type == "写作" or question_type == "填空题":
            spelling_errors = self._check_spelling(student_answer)
            if spelling_errors:
                error_type = "拼写错误"
                suggestion = f"注意单词拼写：'{spelling_errors[0]['original']}'应为'{spelling_errors[0]['corrected']}'"
                confidence = 0.9

            grammar_errors = self._check_grammar(student_answer)
            if grammar_errors and not spelling_errors:
                error_type = "语法错误"
                suggestion = "注意语法结构"
                confidence = 0.8

        return {
            "error_type": error_type or "其他错误",
            "confidence": confidence,
            "suggestion": suggestion,
            "related_knowledge": self._get_related_english_knowledge(question_type)
        }

    def _get_related_english_knowledge(self, question_type: str) -> List[str]:
        knowledge_map = {
            "写作": ["连接词", "句型结构", "时态一致", "词汇多样性"],
            "阅读理解": ["主旨大意", "细节理解", "推理判断", "词义猜测"],
            "完形填空": ["上下文推理", "词汇辨析", "固定搭配", "语法结构"],
            "语法": ["时态", "语态", "非谓语动词", "从句", "虚拟语气"],
            "翻译": ["中英差异", "意译技巧", "直译与意译"]
        }
        return knowledge_map.get(question_type, [])

    def get_feedback_templates(self) -> dict:
        return {
            "encouragement": [
                "Great job! Keep it up!",
                "Excellent work! Your English is improving!",
                "Well done! You've made great progress!",
                "Fantastic! Your writing is getting better!"
            ],
            "strengths_templates": {
                "写作": [
                    "Good use of vocabulary!",
                    "Your ideas are well organized!",
                    "Excellent paragraph structure!",
                    "Great transitions between sentences!",
                    "You expressed your ideas clearly!"
                ],
                "阅读理解": [
                    "You understood the main idea well!",
                    "Your answers are very accurate!",
                    "Good comprehension skills!"
                ],
                "语法": [
                    "Your grammar is excellent!",
                    "You used tenses correctly!",
                    "Good control of sentence structures!"
                ]
            },
            "error_feedback": {
                "拼写错误": {
                    "comment": "There are some spelling mistakes in your work.",
                    "suggestion": "Try to memorize common spelling patterns. You can also use a dictionary to check unfamiliar words.",
                    "common_mistakes": [
                        "i before e, except after c",
                        "double letters in past tense",
                        "silent letters in English words"
                    ]
                },
                "语法错误": {
                    "comment": "There are some grammatical issues that need attention.",
                    "suggestion": "Review the grammar rules and try to use them in context.",
                    "grammar_areas": [
                        "verb tenses",
                        "subject-verb agreement",
                        "article usage",
                        "preposition collocations"
                    ]
                },
                "词汇错误": {
                    "comment": "Some word choices could be improved.",
                    "suggestion": "Try to use more precise vocabulary instead of common general words.",
                    "tips": [
                        "Use a thesaurus to find synonyms",
                        "Learn words in context",
                        "Practice using new vocabulary"
                    ]
                },
                "句型问题": {
                    "comment": "Your sentence structures need some improvement.",
                    "suggestion": "Try to vary your sentence patterns and use more complex structures.",
                    "suggestions": [
                        "Start sentences differently",
                        "Use connecting words",
                        "Combine short sentences"
                    ]
                }
            },
            "writing_guidance": {
                "structure": {
                    "introduction": ["Hook the reader", "Present your topic", "Thesis statement"],
                    "body": ["Topic sentence", "Supporting details", "Examples"],
                    "conclusion": ["Summarize main points", "Restate thesis", "Closing thought"]
                },
                "connectors": {
                    "addition": ["Furthermore", "Moreover", "In addition", "What's more"],
                    "contrast": ["However", "Nevertheless", "On the other hand", "Although"],
                    "cause_effect": ["Therefore", "As a result", "Consequently", "Thus"],
                    "example": ["For instance", "For example", "Such as", "Specifically"]
                },
                "improvement": {
                    "vocabulary": [
                        "Use more advanced vocabulary",
                        "Avoid repetition of common words",
                        "Learn collocations"
                    ],
                    "grammar": [
                        "Use varied sentence structures",
                        "Practice complex sentences",
                        "Master tense usage"
                    ],
                    "content": [
                        "Develop ideas thoroughly",
                        "Provide specific examples",
                        "Ensure logical flow"
                    ]
                }
            },
            "grammar_tips": {
                "tenses": {
                    "present_simple": "He plays football every day.",
                    "past_simple": "She visited Paris last year.",
                    "present_perfect": "I have lived here for 5 years.",
                    "past_perfect": "She had left before I arrived.",
                    "future_simple": "We will go to the cinema tomorrow."
                },
                "conditionals": {
                    "zero": "If you heat water, it boils.",
                    "first": "If it rains, I will stay home.",
                    "second": "If I were rich, I would travel.",
                    "third": "If I had studied, I would have passed."
                }
            }
        }

    def get_knowledge_graph(self) -> dict:
        return {
            "nodes": [
                {"id": "vocabulary_7", "label": "七年级词汇", "level": 1, "topics": ["基础词汇", "日常用语", "简单时态"]},
                {"id": "vocabulary_8", "label": "八年级词汇", "level": 1, "topics": ["中级词汇", "复合时态", "从句"]},
                {"id": "vocabulary_9", "label": "九年级词汇", "level": 1, "topics": ["高级词汇", "复杂句型", "写作词汇"]},
                {"id": "grammar_basic", "label": "基础语法", "level": 1, "topics": ["词性", "句型", "时态基础"]},
                {"id": "grammar_intermediate", "label": "中级语法", "level": 1, "topics": ["从句", "非谓语", "虚拟语气"]},
                {"id": "grammar_advanced", "label": "高级语法", "level": 2, "topics": ["复杂句型", "倒装句", "强调句"]},
                {"id": "reading", "label": "阅读技能", "level": 1, "topics": ["细节理解", "主旨大意", "推理判断"]},
                {"id": "writing", "label": "写作技能", "level": 2, "topics": ["段落写作", "篇章结构", "高级表达"]},
            ],
            "edges": [
                {"from": "vocabulary_7", "to": "vocabulary_8", "relation": "基础"},
                {"from": "vocabulary_8", "to": "vocabulary_9", "relation": "进阶"},
                {"from": "grammar_basic", "to": "grammar_intermediate", "relation": "基础"},
                {"from": "grammar_intermediate", "to": "grammar_advanced", "relation": "进阶"},
                {"from": "vocabulary_8", "to": "reading", "relation": "支撑"},
                {"from": "grammar_intermediate", "to": "writing", "relation": "支撑"},
            ],
            "knowledge_points": {
                "时态": {
                    "types": ["一般现在时", "一般过去时", "一般将来时", "现在进行时", "过去进行时", "现在完成时"],
                    "usage": "表示动作发生的时间"
                },
                "从句": {
                    "types": ["名词性从句", "定语从句", "状语从句"],
                    "usage": "复杂句子结构"
                },
                "非谓语": {
                    "types": ["不定式", "动名词", "分词"],
                    "usage": "简化句子"
                }
            }
        }

    def validate(self) -> dict:
        return {"valid": True}

    def initialize(self) -> bool:
        return True

    def cleanup(self) -> None:
        pass
