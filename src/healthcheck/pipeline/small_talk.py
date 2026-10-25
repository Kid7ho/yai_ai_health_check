"""주소가 아닌 짧은 말 가르기 — 확인 과정에 넣기 전에 바로 답할 말을 고른다.

"안녕하세요"를 보내면 이전에는 확인 과정으로 들어가 "받았습니다(약 15초)"를 보여 주고 15초 뒤에야
"확인하는 대상이 아니에요"라고 답했다. 기다리게 해 놓고 거절하는 셈이다.

규칙 기반 추출은 외부 호출 없이 바로 끝나므로 먼저 돌려 본다. 붙여 넣은 글은 원래 규칙 기반으로만
확인하므로 판단은 확인 과정과 같고 기다림만 없어진다. 순서는 이렇다.

  1. 주장이 잡히거나, 약·치료 이야기(범위 밖), 질병 치료·금지 광고 표현이 있으면 → 확인 과정(None)
  2. 건강 이야기가 없는 짧은 인사 → greeting, 짧은 감사·맞장구 → thanks
  3. 60자 이내이고 약 이름이나 약을 먹는다는 말이 있으면 → medicine (의사·약사에게 물어보라고 한다)
  4. 60자 이내 질문이고 건강 이야기가 있으면 → question (이 서비스는 질문에 답하거나 권하지 않는다)
  5. 성분 사전의 음식이 있는데 주장이 없으면 → 확인 과정(None). 긴 글은 판단을 서두르지 않는다
  6. 건강 이야기(흔한 음식 이름·효능 대상·질병 이름)는 있는데 사전의 음식이 없으면 → unknown_food
  7. 나머지 → off_topic

6은 2026-10-25 가족 테스트에서 더했다. "토마토가 혈압에 좋다"(사전 밖 음식)와 "브루베리는 암 치료에
도움된다"(오타)가 7로 떨어져 건강 정보를 보냈는데 "건강 정보가 담긴 영상 주소나 글을 보내 주세요"가 나갔다.

말 목록은 rules/guide.yaml에 있다.
"""

from __future__ import annotations

import re
from typing import Literal

from healthcheck.pipeline.step3_claims import RuleBasedClaimExtractor, load_patterns, mentions_food_word
from healthcheck.pipeline.step6_response import load_guide

SmallTalk = Literal["greeting", "thanks", "question", "medicine", "unknown_food", "off_topic"]

# 이보다 긴 말은 인사·감사로 보지 않는다(띄어쓰기·문장부호 뺀 글자 수).
SHORT_CHARS = 15
# 질문 답은 이보다 짧은 말에만 한다. 붙여 넣은 광고 글에도 "아직도 고민하세요?" 같은 물음이 흔하다.
QUESTION_CHARS = 60

# 한 글자 효능 대상(간·암·장·눈·뼈)은 다른 말 속에 흔하다("시간", "사장"). 앞이 한글이 아니고
# 뒤에 조사나 이어지는 말이 올 때만 건강 이야기로 본다.
_SINGLE_CHAR_AFTER = r"(?:$|[^가-힣]|에|을|를|이|은|는|도|의|과|와|건강|세포|질환|치료|예방)"


def classify_small_talk(text: str, extractor: RuleBasedClaimExtractor | None = None) -> SmallTalk | None:
    """바로 답할 말이면 그 종류, 확인 과정으로 보낼 말이면 None."""
    text = (text or "").strip()
    if not text:
        return None
    claim_set = (extractor or RuleBasedClaimExtractor()).extract(text)
    if claim_set.claims or not claim_set.in_scope or claim_set.disease_cure_expression or claim_set.prohibited_ad_expression:
        return None

    guide = load_guide()
    compact = "".join(ch for ch in text if ch.isalnum()).lower()
    lowered = text.lower()
    health_words = claim_set.food_mentioned or _mentions_health(text)

    if not health_words and len(compact) <= SHORT_CHARS:
        if _has_any(lowered, guide.get("인사_말")):
            return "greeting"
        if _has_any(lowered, guide.get("감사_말")) or any(compact.startswith(str(w)) for w in guide.get("맞장구_말") or ()):
            return "thanks"
    if len(compact) <= QUESTION_CHARS and _mentions_medicine(text, guide):
        return "medicine"
    if health_words and len(compact) <= QUESTION_CHARS and ("?" in text or "？" in text or _has_any(lowered, guide.get("질문_말"))):
        return "question"
    if claim_set.food_mentioned:
        return None
    if health_words:
        return "unknown_food"
    return "off_topic"


def _mentions_health(text: str) -> bool:
    """흔한 음식 이름, 효능 대상, 질병 이름 중 하나가 있는가. 성분 사전 밖의 건강 이야기를 알아보는 데만 쓴다."""
    patterns = load_patterns()
    if mentions_food_word(text, patterns):
        return True
    for word in (*patterns.effect_targets, *patterns.disease_names):
        if len(word) >= 2:
            if word in text:
                return True
        elif re.search(rf"(?<![가-힣]){re.escape(word)}{_SINGLE_CHAR_AFTER}", text):
            return True
    return False


def _mentions_medicine(text: str, guide: dict) -> bool:
    """약 이름이나 약을 먹는다는 말이 있는가. 마약·예약처럼 '약'으로 끝나는 다른 단어는 먼저 지운다."""
    for word in load_patterns().out_of_scope_excluded_words:
        text = text.replace(word, " " * len(word))
    return _has_any(text.lower(), guide.get("약_말"))


def _has_any(text: str, words) -> bool:
    return any(str(word).lower() in text for word in words or ())
