"""③ 주장 구조화 — (성분·제품명, 주장 효능, 표현 강도) 추출.

발표 자료에는 "③ 구조화와 ⑤ 판정은 규칙 기반 알고리즘이 처리한다"고 적혀 있다.
⑤는 확실히 규칙만으로 가능하다. 그러나 ③이 순수 규칙만으로 가능한지는 검증되지
않았다. 자유 발화 자막에서 (성분, 효능, 강도)를 뽑는 일이기 때문이다.

그래서 인터페이스를 먼저 두고 규칙 기반 구현을 먼저 만든다. 한계는 숨기지 않고
tests/unit/test_claim_extractor.py에 xfail로 기록한다. 어떤 문장이 새는지
테스트 목록만 봐도 드러나야 한다.

규칙 기반 추출이 잡는 것과 놓치는 것은 이 모듈 아래쪽 '알려진 한계'에 적었다.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import yaml

from healthcheck.domain.types import Claim, ClaimSet, Intensity

logger = logging.getLogger(__name__)

RULES_DIR = Path(__file__).resolve().parents[3] / "rules"
DEFAULT_PATTERNS_PATH = RULES_DIR / "claim_patterns.yaml"
DEFAULT_ALIASES_PATH = RULES_DIR / "ingredient_aliases.yaml"
DEFAULT_AD_PATH = RULES_DIR / "ad_violation_patterns.yaml"
DEFAULT_BRAND_PATH = RULES_DIR / "brand_names.yaml"
DEFAULT_ROLES_PATH = RULES_DIR / "authority_roles.yaml"

# 근거 화면에 보여 줄 최대 개수. 긴 글에서 목록이 끝없이 늘지 않게 한다.
MAX_MENTIONS = 5

# 문장 경계. 자막에는 마침표가 아예 없는 경우가 많아서 줄바꿈도 경계로 본다.
_SENTENCE_SPLIT = re.compile(r"[.!?。\n]+")


class ClaimExtractor(Protocol):
    """자막 텍스트에서 주장을 뽑는다."""

    def extract(self, text: str) -> ClaimSet: ...


@dataclass(frozen=True, slots=True)
class _Patterns:
    """규칙 파일에서 읽어 온 표현 목록."""

    disease_cure: tuple[str, ...]
    # 활용형이 많은 치료 동사의 어간. 같은 문장에 질병 이름이 있을 때만 질병 치료 표현으로 본다.
    disease_cure_stems: tuple[str, ...]
    disease_names: tuple[str, ...]
    # 이 표현이 있는 문장은 주장으로 읽지 않는다. 오정보를 바로잡는 문장이다.
    negation: tuple[str, ...]
    # 법령이 금지하는 광고 표현. 적발 기록 조회가 아니라 표현 매칭이다.
    prohibited_ad: tuple[str, ...]
    # 표기 → 표준 브랜드명
    brand_lookup: dict[str, str]
    # 전문가 역할. 긴 표현부터 찾는다.
    roles: tuple[str, ...]
    # 역할 뒤에 이 말이 오면 역할로 보지 않는다. "의사결정"의 "의사"
    role_exclusions: dict[str, tuple[str, ...]]
    effect_by_intensity: tuple[tuple[Intensity, tuple[str, ...]], ...]
    # 자막 어디에 한 번만 나와도 거절하는 표현
    out_of_scope_immediate: tuple[str, ...]
    # 성분 주장이 담긴 문장 안에 함께 있을 때만 거절하는 표현
    out_of_scope_contextual: tuple[str, ...]
    # '약'으로 끝나는 다른 단어(마약, 예약). 즉시 거절 표현이 이 단어의 일부면 거절하지 않는다
    out_of_scope_excluded_words: tuple[str, ...]
    effect_targets: tuple[str, ...]
    # 표기 → 표준 성분명
    ingredient_lookup: dict[str, str]
    # 바로 앞에 한글이 붙으면 성분으로 보지 않는 표기. "줄여주고"의 "여주"
    strict_left_ingredients: frozenset[str] = frozenset()
    # 흔한 음식 이름. 안내 문구를 고를 때만 쓰고 판정·검증에는 쓰지 않는다.
    food_words: tuple[str, ...] = ()
    # 틀린 표기 → 바른 표기. 글자 수가 같은 것만 쓴다
    typo_map: dict[str, str] = field(default_factory=dict)
    # 자모 한 개 차이지만 성분 이름으로 고치지 않는 말
    fuzzy_exclusions: frozenset[str] = frozenset()


@lru_cache(maxsize=4)
def load_patterns(
    patterns_path: Path | str = DEFAULT_PATTERNS_PATH,
    aliases_path: Path | str = DEFAULT_ALIASES_PATH,
    ad_path: Path | str = DEFAULT_AD_PATH,
    brand_path: Path | str = DEFAULT_BRAND_PATH,
    roles_path: Path | str = DEFAULT_ROLES_PATH,
) -> _Patterns:
    """규칙 파일을 읽는다. 판정 규칙표와 같은 이유로 코드에 넣지 않는다."""
    raw = yaml.safe_load(Path(patterns_path).read_text(encoding="utf-8")) or {}
    aliases = yaml.safe_load(Path(aliases_path).read_text(encoding="utf-8")) or {}

    effects = raw.get("효능_표현") or {}
    disease_cure = tuple(raw.get("질병_치료_표현") or ())

    # 강도가 센 것부터 본다. 한 문장에 '좋다'와 '낫는다'가 같이 있으면 단정으로 읽는다.
    # 질병 치료 표현은 그 자체로 가장 센 단정이므로 ASSERTIVE 목록에 합친다.
    # '완치시킨다'를 완화 표현으로 읽으면 표현 강도가 거꾸로 기록된다.
    by_intensity: list[tuple[Intensity, tuple[str, ...]]] = []
    for intensity in ("ASSERTIVE", "SUGGESTIVE", "UNCERTAIN"):
        expressions = tuple(effects.get(intensity) or ())
        if intensity == "ASSERTIVE":
            expressions = tuple(dict.fromkeys(expressions + disease_cure))
        by_intensity.append((intensity, expressions))

    scope = raw.get("범위_밖_표현") or {}
    immediate = tuple(scope.get("즉시_거절") or ())
    contextual = tuple(scope.get("문맥_판단") or ())
    excluded_words = tuple(scope.get("즉시_거절_제외_단어") or ())

    targets: list[str] = []
    for group in (raw.get("효능_대상") or {}).values():
        targets.extend(group or ())

    ad_raw = yaml.safe_load(Path(ad_path).read_text(encoding="utf-8")) or {}
    prohibited_ad: list[str] = []
    for key, group in ad_raw.items():
        if key != "version" and isinstance(group, list):
            prohibited_ad.extend(group or ())

    brand_raw = yaml.safe_load(Path(brand_path).read_text(encoding="utf-8")) or {}
    brand_lookup: dict[str, str] = {}
    for standard, variants in (brand_raw.get("브랜드") or {}).items():
        brand_lookup[str(standard)] = str(standard)
        for variant in variants or ():
            brand_lookup[str(variant)] = str(standard)

    roles_raw = yaml.safe_load(Path(roles_path).read_text(encoding="utf-8")) or {}
    roles = tuple(sorted(set(roles_raw.get("역할") or ()), key=len, reverse=True))
    role_exclusions = {
        str(role): tuple(followers or ())
        for role, followers in (roles_raw.get("제외_뒤따름") or {}).items()
    }

    lookup: dict[str, str] = {}
    for standard, variants in (aliases.get("성분") or {}).items():
        lookup[standard] = standard
        for variant in variants or ():
            lookup[variant] = standard

    strict_left = frozenset(
        variant
        for standard in (aliases.get("앞말_붙으면_제외") or ())
        for variant, mapped in lookup.items()
        if mapped == standard
    )

    return _Patterns(
        disease_cure=disease_cure,
        disease_cure_stems=tuple(raw.get("질병_치료_어간") or ()),
        disease_names=tuple(raw.get("질병_이름") or ()),
        negation=tuple(raw.get("부정_표현") or ()),
        prohibited_ad=tuple(prohibited_ad),
        brand_lookup=brand_lookup,
        roles=roles,
        role_exclusions=role_exclusions,
        effect_by_intensity=tuple(by_intensity),
        out_of_scope_immediate=immediate,
        out_of_scope_contextual=contextual,
        out_of_scope_excluded_words=excluded_words,
        # 긴 표기를 먼저 맞춰야 '혈당'이 '혈당 조절'을 가로채지 않는다.
        effect_targets=tuple(sorted(set(targets), key=len, reverse=True)),
        ingredient_lookup=lookup,
        strict_left_ingredients=strict_left,
        food_words=tuple(raw.get("일반_음식_이름") or ()),
        typo_map={
            str(wrong): str(right)
            for wrong, right in (raw.get("흔한_오타") or {}).items()
            if len(str(wrong)) == len(str(right))
        },
        fuzzy_exclusions=frozenset(str(word) for word in raw.get("근사_비교_제외") or ()),
    )


def mentions_food_word(text: str, patterns=None) -> bool:
    """흔한 음식 이름이 글에 나오는가. 판정이 아니라 안내 문구를 고를 때만 쓴다."""
    patterns = patterns or load_patterns()
    return any(word in text for word in patterns.food_words)


class RuleBasedClaimExtractor:
    """성분명 사전 매칭 + 효능 표현 패턴 매칭.

    외부 호출이 없다. 사전과 패턴 파일만 읽는다.
    """

    def __init__(
        self,
        patterns_path: Path | str = DEFAULT_PATTERNS_PATH,
        aliases_path: Path | str = DEFAULT_ALIASES_PATH,
    ) -> None:
        self._patterns = load_patterns(patterns_path, aliases_path)

    def extract(self, text: str) -> ClaimSet:
        patterns = self._patterns
        text = _normalize(_blank_reference_lines(text or ""), patterns)

        # 의약품을 대체하라는 표현은 어디에 한 번만 나와도 거절한다.
        # 가장 위험한 유형이므로 문맥을 따지지 않는다.
        out_of_scope = _contains_refusal(
            text, patterns.out_of_scope_immediate, patterns.out_of_scope_excluded_words
        )

        # 긴 글에서는 성분이 언급된 문장 주변만 본다. 4천 자 블로그 글에서
        # 성분과 아무 관계 없는 문장까지 훑으면 엉뚱한 짝이 생기고, 곁가지
        # 문장 하나 때문에 글 전체 판정이 뒤집힌다.
        sentences = _focus(text, patterns.ingredient_lookup, patterns.strict_left_ingredients)

        claims: list[Claim] = []
        seen: set[tuple[str, str]] = set()
        disease_cure = False
        prohibited_ad = False
        # 의료 단어가 섞인 문장에서만 주장이 나왔는지 따지기 위해 둔다.
        medical_context = False

        # 질병 치료 표현과 금지 광고 표현은 글 전체 문장에서 찾는다. 주장처럼 성분 주변만 보면
        # 성분 이름이 없는 제목("당뇨 완치 환자들이 먹은 '이것'")을 놓친다(2026-09-17 실제 링크 점검).
        # 문장 단위 조건(부정문 제외, 성분·효능 대상·질병 이름 동반)은 그대로 둔다.
        for sentence, offset in _sentences(text):
            if _contains_any(sentence, patterns.negation):
                continue
            if self._is_disease_cure(sentence):
                disease_cure = True
            # 법령이 금지하는 광고 표현. 부정문은 위에서 건너뛰었으므로
            # "부작용이 없다는 말은 거짓"과 같은 문장은 여기 오지 않는다.
            if _contains_any(sentence, patterns.prohibited_ad):
                prohibited_ad = True

        for sentence, offset in sentences:
            # 오정보를 바로잡는 문장은 주장으로 읽지 않는다. 이 처리가 없으면
            # "암이 낫는다는 얘기가 절대 아니에요" 같은 문장이 WARNING을
            # 유발한다. 판정 방향이 반대로 뒤집히는 가장 위험한 오판이었다.
            if _contains_any(sentence, patterns.negation):
                logger.debug("부정·반박 문장으로 보고 건너뛴다: %s", sentence[:60])
                continue

            sentence_claims = self._claims_in_sentence(sentence, offset)

            # 의료 이야기에 흔히 나오는 단어가 주장이 실린 문장에 섞이면 그
            # 문장의 주장은 검증하지 않는다. 글 전체를 거절하지는 않는다.
            # 실채널에서 공유된 홍삼 연구 소개 블로그가 "기존의 호르몬 치료나
            # 수술적 치료는", "항생제 투여로 … 마우스 모델" 두 문장 때문에 통째로
            # 범위 밖이 됐다. 주장이 전부 이런 문장에만 있을 때만 거절한다.
            if sentence_claims and _contains_any(sentence, patterns.out_of_scope_contextual):
                logger.debug("의료 단어가 섞인 문장의 주장은 검증하지 않는다: %s", sentence[:60])
                medical_context = True
                continue

            for claim in sentence_claims:
                key = (claim.ingredient, claim.claimed_effect)
                if key not in seen:
                    seen.add(key)
                    claims.append(claim)

        if medical_context and not claims:
            out_of_scope = True

        return ClaimSet(
            claims=tuple(claims),
            in_scope=not out_of_scope,
            disease_cure_expression=disease_cure,
            prohibited_ad_expression=prohibited_ad,
            # 브랜드와 역할은 글 전체에서 찾는다. 긴 글에서 성분 주변만 보면
            # 제목의 "의사가 알려주는" 같은 표현을 놓친다.
            brands=_find_brands(text, patterns.brand_lookup),
            authority_roles=_find_roles(text, patterns.roles, patterns.role_exclusions),
            extraction_failed=not claims,
            food_mentioned=bool(claims) or bool(_find_ingredients(text, patterns.ingredient_lookup, patterns.strict_left_ingredients)),
        )

    def _is_disease_cure(self, sentence: str) -> bool:
        """이 문장이 질병을 낫게 한다고 말하는가.

        확정 표현('완치', '낫는다')은 성분이나 효능 대상이 같은 문장에 있으면 인정한다.
        글 전체에서 찾으면 4천 자 홍삼 가이드 글에 '완치'가 한 번 나온 것만으로 '주의하세요'가 됐다.
        활용형이 많은 어간('사라지', '없애', '죽이')은 질병 이름이 같은 문장에 있을 때만 인정한다.
        "피로가 싹 사라집니다"는 질병 치료 주장이 아니다.
        """
        patterns = self._patterns
        # "영양제보다 낫습니다"의 '낫다'는 비교이지 병이 낫는다는 말이 아니다.
        sentence = _COMPARATIVE_BETTER.sub("", sentence)
        if _contains_any(sentence, patterns.disease_cure) and self._is_about_effect(sentence):
            return True
        return _contains_any(sentence, patterns.disease_cure_stems) and _contains_any(
            sentence, patterns.disease_names
        )

    def _is_about_effect(self, sentence: str) -> bool:
        """이 문장이 성분이나 효능 대상을 말하고 있는가.

        질병 치료 표현이 성분·효능 이야기와 같은 문장에 있어야 주장으로 본다.
        "완치라는 말은 조심해야 합니다" 같은 일반론을 주장으로 읽지 않기 위한
        조건이다. 대명사로 성분을 지칭하는 "이 즙 드시면 당뇨가 낫습니다"는
        효능 대상(당뇨)이 잡혀서 그대로 걸린다.
        """
        patterns = self._patterns
        if _find_ingredients(sentence, patterns.ingredient_lookup, patterns.strict_left_ingredients):
            return True
        return bool(_find_first_each(sentence, patterns.effect_targets))

    def _claims_in_sentence(self, sentence: str, offset: int) -> list[Claim]:
        patterns = self._patterns

        ingredients = _find_ingredients(sentence, patterns.ingredient_lookup, patterns.strict_left_ingredients)
        if not ingredients:
            return []

        targets = _find_first_each(sentence, patterns.effect_targets)
        # 효능 표현이 없으면 주장이 아니다. 성분과 신체 부위가 같은 문장에 나왔을
        # 뿐이다. 실제 영상 자막에서 "홍삼 / 눈", "홍삼 / 뼈"처럼 주장이 아닌 짝이
        # 10건 가까이 잡혔다. 질병 치료 표현은 별도로 문장 전체에서 잡는다.
        effects = _effect_matches(sentence, patterns.effect_by_intensity)
        if not effects:
            return []

        claims: list[Claim] = []
        for standard, raw_name, position in ingredients:
            pair = _best_pair(position, targets, effects)
            if pair is None:
                # 문장에 효능 표현은 있지만 이 성분에서 너무 멀다. 긴 기사 한 문장에
                # 여러 이야기가 들어 있는 경우다.
                continue
            intensity, target, effect = pair
            effect_text = _effect_text(sentence, target, effect)
            if not effect_text:
                continue
            start = position
            end = position + len(raw_name)
            starts = [position, effect[0]] + ([target[1]] if target else [])
            # 보여 줄 구절은 같은 절에 있는 효능 표현 끝까지 담는다. "면역력 증진에
            # 도움을"처럼 표현이 두 개면 뒤쪽까지 담아야 뜻이 끊기지 않는다.
            statement = _statement(sentence, min(starts), max(end, _clause_effect_end(sentence, effect, effects)))
            claims.append(
                Claim(
                    ingredient=standard,
                    claimed_effect=effect_text,
                    intensity=intensity,
                    span=(offset + start, offset + end),
                    raw_ingredient=raw_name if raw_name != standard else None,
                    statement=statement or None,
                )
            )
        return claims


class LlmClaimExtractor:
    """자리만 비워 둔다. 이번 단계에서는 구현하지 않는다.

    규칙 기반 추출이 놓치는 문장 유형(대명사 지칭, 문장을 넘나드는 주장,
    비유 표현, 반박문 오인)을 메우려면 결국 이 자리가 필요하다.
    다만 도입 여부는 규칙 기반의 한계를 실제 자막으로 측정한 뒤에 정한다.

    ClaimExtractor 인터페이스를 그대로 만족시키면 되므로, 파이프라인 다른
    부분은 건드리지 않고 교체할 수 있다.
    """

    def extract(self, text: str) -> ClaimSet:  # pragma: no cover - 미구현
        raise NotImplementedError(
            "LlmClaimExtractor는 아직 구현하지 않았습니다. "
            "규칙 기반 추출의 한계를 실제 자막으로 측정한 뒤 도입 여부를 정합니다."
        )


# ─────────────────────────────────────────────────────────────
# 내부 도구
# ─────────────────────────────────────────────────────────────


# 출처 목록 줄. 블로그 글 끝에 "<기사 제목>, 언론사" 형태로 이어 붙는다.
# 기사 제목에 효능 표현이 들어 있어 여러 제목이 한 주장으로 묶였다.
_CITATION = re.compile(r"<[^<>\n]{2,}>")
_REFERENCE_HEAD = re.compile(r"^\s*[\[(]?\s*(?:출처|참고\s*자료|참고\s*문헌|참고|자료\s*출처|references?|sources?)\s*[\])]?\s*[:：]?", re.IGNORECASE)
_HASHTAGS_ONLY = re.compile(r"^\s*(?:#\S+\s*){2,}$")


def _blank_reference_lines(text: str) -> str:
    """출처 목록과 해시태그 줄을 같은 길이의 공백으로 바꾼다.

    지우지 않고 공백으로 바꾸는 이유는 주장의 span이 원문 위치를 가리키기 때문이다.
    """
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if (
            len(_CITATION.findall(line)) >= 2
            or _REFERENCE_HEAD.match(line)
            or _HASHTAGS_ONLY.match(line)
        ):
            lines[index] = " " * len(line)
    return "\n".join(lines)


def _sentences(text: str) -> list[tuple[str, int]]:
    """문장과 원문에서의 시작 위치를 함께 돌려준다.

    자막에는 마침표가 없는 경우가 많다. 그런 자막은 전체가 한 문장이 되고,
    멀리 떨어진 성분과 효능이 엉뚱하게 짝지어질 수 있다. 알려진 한계다.
    """
    result: list[tuple[str, int]] = []
    position = 0
    for chunk in _SENTENCE_SPLIT.split(text):
        if chunk.strip():
            start = text.find(chunk, position)
            result.append((chunk, start if start >= 0 else position))
        position += len(chunk) + 1
    return result


# 이보다 긴 글은 성분 언급 주변만 본다. 자막과 기사 모두 이 길이를 넘는다.
_FOCUS_MIN_LENGTH = 1500
# 성분이 언급된 문장의 앞뒤로 몇 문장까지 함께 볼지.
_FOCUS_WINDOW = 1


def _focus(
    text: str, lookup: dict[str, str], strict_left: frozenset[str] = frozenset()
) -> list[tuple[str, int]]:
    """볼 문장을 고른다.

    짧은 글은 전부 본다. 긴 글은 성분이 언급된 문장과 그 앞뒤 한 문장만
    본다. 성분 이야기가 없는 구간에서 주장을 만들 수는 없고, 그 구간의
    곁가지 표현이 판정을 바꾸는 것이 실제 문제였다.

    성분을 한 번도 찾지 못하면 전체를 돌려준다. 성분명 사전이 좁아서
    못 찾은 경우인데, 그때 글을 통째로 버리면 질병 표현도 놓친다.
    """
    sentences = _sentences(text)
    if len(text) <= _FOCUS_MIN_LENGTH or len(sentences) <= 3:
        return sentences

    hits = [
        index
        for index, (sentence, _) in enumerate(sentences)
        if _find_ingredients(sentence, lookup, strict_left)
    ]
    if not hits:
        return sentences

    keep: set[int] = set()
    for index in hits:
        for offset in range(-_FOCUS_WINDOW, _FOCUS_WINDOW + 1):
            neighbor = index + offset
            if 0 <= neighbor < len(sentences):
                keep.add(neighbor)

    return [sentences[index] for index in sorted(keep)]


def _find_brands(text: str, lookup: dict[str, str]) -> tuple[str, ...]:
    """본문에 나온 브랜드를 처음 나온 순서대로 돌려준다.

    영문 표기는 단어 경계로 찾는다. "GNC"가 다른 영문 단어 안에서 잡히지 않게 한다.
    """
    found: list[tuple[int, str]] = []
    for variant, standard in lookup.items():
        if re.fullmatch(r"[A-Za-z0-9]+", variant):
            match = re.search(rf"(?<![A-Za-z0-9]){re.escape(variant)}(?![A-Za-z0-9])", text)
            position = match.start() if match else -1
        else:
            position = text.find(variant)
        if position >= 0:
            found.append((position, standard))

    ordered: list[str] = []
    for _, standard in sorted(found):
        if standard not in ordered:
            ordered.append(standard)
    return tuple(ordered[:MAX_MENTIONS])


def _find_roles(
    text: str, roles: tuple[str, ...], exclusions: dict[str, tuple[str, ...]]
) -> tuple[str, ...]:
    """본문에 나온 전문가 역할을 처음 나온 순서대로 돌려준다.

    긴 표현을 먼저 찾고 그 자리를 비워 둔다. "한의사"가 "의사"로 한 번 더
    잡히지 않게 한다. "의사결정"처럼 다른 뜻으로 쓰인 경우는 뒤따르는 말로 거른다.
    """
    taken: list[tuple[int, int]] = []
    found: list[tuple[int, str]] = []

    for role in roles:
        start = text.find(role)
        while start >= 0:
            end = start + len(role)
            overlaps = any(a <= start < b or a < end <= b for a, b in taken)
            excluded = any(text.startswith(follow, end) for follow in exclusions.get(role, ()))
            if not overlaps and not excluded:
                taken.append((start, end))
                found.append((start, role))
            start = text.find(role, end)

    ordered: list[str] = []
    for _, role in sorted(found):
        if role not in ordered:
            ordered.append(role)
    return tuple(ordered[:MAX_MENTIONS])


def _contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


_COMPARATIVE_BETTER = re.compile(r"보다\s*(훨씬\s*|더\s*)?낫\w*")


def _contains_refusal(text: str, needles: tuple[str, ...], excluded_words: tuple[str, ...]) -> bool:
    """즉시 거절 표현이 있는가. '마약 끊'처럼 '약'으로 끝나는 다른 단어의 일부면 세지 않는다."""
    for needle in needles:
        start = text.find(needle)
        while start >= 0:
            part_of_other_word = needle.startswith("약") and any(
                text[max(0, start - len(word) + 1) : start] == word[:-1] for word in excluded_words
            )
            if not part_of_other_word:
                return True
            start = text.find(needle, start + 1)
    return False


# ─────────────────────────────────────────────────────────────
# 오타·띄어쓰기 바로잡기 (2026-10-25)
#
# 어르신 글과 자동 자막에는 "홍 삼", "브루베리", "면연력", "좋데요"가 흔하다. 98건 점검에서
# 글자를 그대로만 찾아 29건만 알아들었다. 바로잡은 글도 원문과 글자 수가 같게 둔다.
# 주장 위치(span)가 원문을 가리키고, _blank_reference_lines도 같은 방식을 쓴다.
# ─────────────────────────────────────────────────────────────

_ELLIPSIS = re.compile(r"\.{2,}|…")
_HANGUL_RUN = re.compile(r"[가-힣]+")
_CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
_JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
_JONG = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
# 자모 한 개 차이로 고치는 성분 이름의 최소 글자 수. 두 글자 이름(홍삼·마늘)은 '마눌'처럼
# 다른 뜻의 말이 많아 흔한_오타 목록으로만 고친다.
_FUZZY_MIN = 3


def _normalize(text: str, patterns: _Patterns) -> str:
    """흔한 오타와 낱말 속 공백을 바로잡는다. 글자 수는 바꾸지 않는다."""
    fixes: list[tuple[str, str]] = []
    # 말줄임표는 문장 끝이 아니다. "홍삼...면역력에...좋아요"가 세 문장으로 갈라졌다.
    text = _ELLIPSIS.sub(lambda m: " " * len(m.group(0)), text)
    text = _fix_latin_case(text, patterns.ingredient_lookup)
    for wrong, right in patterns.typo_map.items():
        if wrong in text:
            fixes.append((wrong, right))
            text = text.replace(wrong, right)
    text = _join_split_words(text, patterns, fixes)
    text = _fix_near_ingredients(text, patterns, fixes)
    if fixes:
        logger.info("오타·띄어쓰기 고침 %s", ", ".join(f"{a}→{b}" for a, b in fixes))
    return text


def _fix_latin_case(text: str, lookup: dict[str, str]) -> str:
    """영문이 섞인 표기(비타민C, CoQ10, omega3)는 대소문자를 가리지 않는다. 앞뒤가 영문이면 낱말 속이라 뺀다."""
    for variant in lookup:
        if not re.search("[A-Za-z]", variant):
            continue
        text = re.sub(rf"(?<![A-Za-z]){re.escape(variant)}(?![A-Za-z])", variant, text, flags=re.IGNORECASE)
    return text


def _join_split_words(text: str, patterns: _Patterns, fixes: list[tuple[str, str]]) -> str:
    """사전 이름과 효능 대상 안에 낀 공백 하나를 앞으로 옮긴다. "홍 삼이" → " 홍삼이".

    두 글자 말은 앞이 한글이 아니고 뒤에 조사·공백이 올 때만 붙인다. 떨어진 두 조각이 각각
    아는 말이면("관절 염증") 붙이지 않는다.
    """
    known = set(patterns.effect_targets) | set(patterns.ingredient_lookup)
    words = {
        word
        for word in (*patterns.effect_targets, *set(patterns.ingredient_lookup.values()))
        if len(word) >= 2 and _HANGUL_RUN.fullmatch(word)
    } | {variant for variant in patterns.ingredient_lookup if len(variant) >= _FUZZY_MIN and _HANGUL_RUN.fullmatch(variant)}
    for word in sorted(words, key=len, reverse=True):
        for cut in range(1, len(word)):
            left, right = word[:cut], word[cut:]
            if left in known and len(left) >= 2:
                continue
            split = f"{left} {right}"
            # 앞 조각은 낱말 첫머리여야 한다. "최고 혈압"이 "최 고혈압"이 됐다.
            if len(word) == 2:
                pattern = rf"(?<![가-힣]){re.escape(split)}(?=[{_PARTICLES}]|\s|$)"
            else:
                pattern = rf"(?<![가-힣]){re.escape(split)}"
            if re.search(pattern, text):
                fixes.append((split, word))
                text = re.sub(pattern, f" {word}", text)
    return text


def _jamo(word: str) -> str:
    out: list[str] = []
    for char in word:
        if _is_hangul(char):
            code = ord(char) - 0xAC00
            out.append(_CHO[code // 588] + _JUNG[(code % 588) // 28] + (_JONG[code % 28].strip()))
        else:
            out.append(char)
    return "".join(out)


def _one_edit(a: str, b: str) -> bool:
    """자모 한 개를 바꾸거나 빼거나 더하면 같은가."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1 :] == short for i in range(len(long_)))


def _fix_near_ingredients(text: str, patterns: _Patterns, fixes: list[tuple[str, str]]) -> str:
    """세 글자 이상 성분 이름·효능 대상과 자모 한 개 차이인 말을 그 이름으로 고친다("브루베리", "맨역력").

    효능 표현이 있고, 성분·효능 대상·질병 이름 중 하나가 바르게 쓰인 문장에서만 고친다. 실제 기사에서
    "비타민이 풍부하고"를 비타민디로, "신장병"을 심장병으로 바꿔 없는 주장을 만든 적이 있어
    아는 말, 아는 말에 조사가 붙은 꼴("비타민"+"이"), 근사_비교_제외는 건드리지 않는다.
    """
    names = sorted(
        {
            v
            for v in (*patterns.ingredient_lookup, *patterns.effect_targets)
            if len(v) >= _FUZZY_MIN and _HANGUL_RUN.fullmatch(v)
        },
        key=len,
        reverse=True,
    )
    known = set(patterns.ingredient_lookup) | set(patterns.effect_targets) | set(patterns.food_words) | set(
        patterns.disease_names
    )
    effects = tuple(e for _, group in patterns.effect_by_intensity for e in group)
    name_jamo = {name: _jamo(name) for name in names}
    chars = list(text)
    offset = 0
    for sentence in re.split(r"([.!?。\n]+)", text):
        start_of_sentence = offset
        offset += len(sentence)
        if not (_contains_any(sentence, effects) and (
            _find_first_each(sentence, patterns.effect_targets)
            or _contains_any(sentence, patterns.disease_names)
            or _find_ingredients(sentence, patterns.ingredient_lookup, patterns.strict_left_ingredients)
        )):
            continue
        for run in _HANGUL_RUN.finditer(sentence):
            word = run.group(0)
            position = 0
            while position < len(word):
                exact = next((n for n in names if word.startswith(n, position)), None)
                if exact:
                    position += len(exact)
                    continue
                hit = None
                for name in names:
                    segment = word[position : position + len(name)]
                    if len(segment) != len(name) or segment in known or segment in patterns.fuzzy_exclusions:
                        continue
                    # 아는 말에 한 글자가 붙은 꼴은 고치지 않는다. "비타민이"→비타민디, "관절임"→관절염
                    if segment[:-1] in known or (segment[-1] in _PARTICLES and segment[:-1] == name[:-1]):
                        continue
                    if _one_edit(_jamo(segment), name_jamo[name]):
                        hit = (segment, name)
                        break
                if hit is None:
                    position += 1
                    continue
                at = start_of_sentence + run.start() + position
                chars[at : at + len(hit[1])] = hit[1]
                fixes.append(hit)
                position += len(hit[1])
    return "".join(chars)


def _is_hangul(char: str) -> bool:
    return "가" <= char <= "힣"


def _find_ingredients(
    sentence: str, lookup: dict[str, str], strict_left: frozenset[str] = frozenset()
) -> list[tuple[str, str, int]]:
    """(표준 성분명, 원문 표기, 위치) 목록. 긴 표기를 먼저 맞춘다.

    strict_left에 있는 표기는 바로 앞에 한글이 붙으면 성분으로 보지 않는다.
    "줄여주고"의 "여주"가 성분으로 잡혔다.
    """
    found: list[tuple[str, str, int]] = []
    taken: list[tuple[int, int]] = []

    for variant in sorted(lookup, key=len, reverse=True):
        start = sentence.find(variant)
        while start >= 0:
            end = start + len(variant)
            if variant in strict_left and start > 0 and _is_hangul(sentence[start - 1]):
                start = sentence.find(variant, end)
                continue
            # '홍삼'이 '홍삼농축액' 안에서 다시 잡히는 것을 막는다.
            if not any(a <= start and end <= b for a, b in taken):
                taken.append((start, end))
                found.append((lookup[variant], variant, start))
            start = sentence.find(variant, end)

    return sorted(found, key=lambda item: item[2])


# 한 글자나 두 글자 효능 대상은 다른 단어 안에서 잡힌다. 실제 자막에서
# '장'이 '연구소장'과 '판매량'에, '간'이 '기간 동안'에 걸렸다. 그래서 짧은
# 대상은 앞이 한글이 아니고 뒤가 조사나 관련 명사일 때만 인정한다.
_SHORT_TARGET_MAX = 2
_PARTICLES = "이가은는을를에의도과와만"
_TAIL_WORDS = ("건강", "기능", "질환", "질병")


def _short_target_pattern(needle: str) -> re.Pattern[str]:
    tails = "|".join(_TAIL_WORDS)
    # 띄어 쓰지 않은 "블루베리가눈에좋아요"도 잡는다. 앞이 한글이면 그 글자가 조사(이·가·은·는)이고
    # 그 앞도 한글일 때만 인정한다. "사이", "이이" 뒤는 낱말 속이라 뺀다(2026-10-25).
    return re.compile(
        rf"(?:(?<![가-힣])|(?<=[가-힣][이가은는]))(?<!사이)(?<!이이){re.escape(needle)}"
        rf"(?=[{_PARTICLES}]|\s*(?:{tails})|\s|$)"
    )


def _find_first_each(sentence: str, needles: tuple[str, ...]) -> list[tuple[str, int]]:
    """효능 대상과 그 위치."""
    found: list[tuple[str, int]] = []
    for needle in needles:
        if len(needle) <= _SHORT_TARGET_MAX:
            match = _short_target_pattern(needle).search(sentence)
            position = match.start() if match else -1
        else:
            position = sentence.find(needle)

        if position >= 0 and not any(
            needle in other and needle != other for other, _ in found
        ):
            found.append((needle, position))
    return sorted(found, key=lambda item: item[1])


def _find_intensity(
    sentence: str, by_intensity: tuple[tuple[Intensity, tuple[str, ...]], ...]
) -> tuple[Intensity, int | None, int]:
    """표현 강도, 그 강도의 표현이 처음 나온 위치, 마지막 표현이 끝나는 위치.

    강도가 센 것부터 본다. 효능 표현이 하나도 없으면 추측으로 둔다.
    끝 위치는 보여 줄 구절에만 쓴다. "면역력 증진에 도움을"은 '증진'과 '도움'이
    함께 걸리므로 뒤쪽 '도움'까지 담아야 뜻이 끊기지 않는다.
    """
    for intensity, expressions in by_intensity:
        found = [(sentence.find(e), len(e)) for e in expressions]
        found = [(p, n) for p, n in found if p >= 0]
        if found:
            position = min(p for p, _ in found)
            # 같은 절(문장부호 전)에 있는 표현까지만 담는다. 쉼표 뒤의 다른 이야기로
            # 구절이 늘어나지 않게 한다.
            stops = [i for i in range(position, len(sentence)) if sentence[i] in _STATEMENT_STOP]
            limit = stops[0] if stops else len(sentence)
            return intensity, position, max(p + n for p, n in found if p < limit)
    return "UNCERTAIN", None, 0


# 효능 표현 뒤로 몇 어절까지 보여 줄지. "도움을 / 줄 / 수 / 있다"를 담는다.
_STATEMENT_TAIL_WORDS = 3
_STATEMENT_MAX = 60
_STATEMENT_STOP = ".!?,;\n"


def _statement(sentence: str, start: int, effect_end: int) -> str:
    """어르신에게 보여 줄 원문 구절. 성분부터 효능 표현 뒤 몇 어절까지다.

    이전에는 "홍삼이(가) 면역력 증진에"처럼 조사를 붙여 만든 문구에 효능 표현
    끝이 잘려 나갔다. 원문을 그대로 쓰면 조사도 맞고 뜻도 온전하다.
    """
    end = effect_end
    # 효능 표현이 든 어절의 끝까지 간다.
    while end < len(sentence) and not sentence[end].isspace() and sentence[end] not in _STATEMENT_STOP:
        end += 1
    for _ in range(_STATEMENT_TAIL_WORDS):
        if end >= len(sentence) or sentence[end] in _STATEMENT_STOP:
            break
        next_end = end
        while next_end < len(sentence) and sentence[next_end].isspace():
            next_end += 1
        while (
            next_end < len(sentence)
            and not sentence[next_end].isspace()
            and sentence[next_end] not in _STATEMENT_STOP
        ):
            next_end += 1
        if next_end == end:
            break
        end = next_end

    text = " ".join(sentence[start:end].split()).strip(" ,·")
    if len(text) > _STATEMENT_MAX:
        text = text[: _STATEMENT_MAX - 1].rstrip() + "…"
    return text


def _nearest(targets: list[tuple[str, int]], position: int) -> tuple[str, int] | None:
    """성분에서 가장 가까운 효능 대상."""
    if not targets:
        return None
    return min(targets, key=lambda item: abs(item[1] - position))


# 성분·효능 대상·효능 표현이 문장 안에서 너무 멀면 한 주장이 아니다. 긴 기사 한 문장에
# 여러 이야기가 들어 있어 "관절염 환자 79명이 40개월 동안 하루 4g의 동결건조 블루베리
# 분말을"이 효능 문구로 잡혔다(2026-09-16 실측).
_MAX_TARGET_TO_EFFECT = 40
_MAX_INGREDIENT_TO_EFFECT = 80
_MAX_EFFECT_TEXT = 30


def _effect_matches(
    sentence: str, by_intensity: tuple[tuple[Intensity, tuple[str, ...]], ...]
) -> list[tuple[Intensity, int, int]]:
    """문장에 있는 효능 표현 전부. (강도, 시작, 끝)"""
    found: list[tuple[Intensity, int, int]] = []
    for intensity, expressions in by_intensity:
        for expression in expressions:
            position = sentence.find(expression)
            if position >= 0:
                found.append((intensity, position, position + len(expression)))
    return found


def _best_pair(
    ingredient_pos: int,
    targets: list[tuple[str, int]],
    effects: list[tuple[Intensity, int, int]],
) -> tuple[Intensity, tuple[str, int] | None, tuple[int, int]] | None:
    """이 성분과 짝지을 (효능 대상, 효능 표현). 가까운 짝을 고른다.

    효능 대상(질병명·신체기능)이 붙어 있어야 주장으로 본다. 대상 없이 "몸에 좋다"만
    있는 문장은 무엇에 좋다는 것인지 검증할 수 없어 주장으로 세지 않는다.

    대상이 표현 앞에 있는 짝을 먼저 본다. 한국어는 "면역력 저하를 개선하고"처럼
    대상이 앞에 오므로, 뒤쪽 대상과 짝지으면 "개선하고"만 남아 뜻이 사라진다.
    """
    best: tuple[tuple[int, int, int], tuple] | None = None
    for intensity, start, end in effects:
        if abs(start - ingredient_pos) > _MAX_INGREDIENT_TO_EFFECT:
            continue
        near = [t for t in targets if abs(t[1] - start) <= _MAX_TARGET_TO_EFFECT]
        if not near:
            continue
        before = [t for t in near if t[1] <= start]
        target = min(before or near, key=lambda t: abs(t[1] - start))
        score = (0 if before else 1, abs(target[1] - start), abs(start - ingredient_pos))
        if best is None or score < best[0]:
            best = (score, (intensity, target, (start, end)))
    return best[1] if best else None


def _clause_effect_end(
    sentence: str, chosen: tuple[int, int], effects: list[tuple[Intensity, int, int]]
) -> int:
    """고른 효능 표현과 같은 절에 있는 표현 중 가장 뒤쪽 끝."""
    stops = [i for i in range(chosen[0], len(sentence)) if sentence[i] in _STATEMENT_STOP]
    limit = stops[0] if stops else len(sentence)
    return max(end for _, start, end in effects if chosen[0] <= start < limit)


def _effect_text(
    sentence: str, target: tuple[str, int] | None, effect: tuple[int, int]
) -> str:
    """주장 효능 문구. 효능 대상부터 효능 표현 끝까지의 원문을 잘라 쓴다.

    길면 효능 대상부터로 줄인다. 이 문구는 식약처 기능성 문구 대조와 학술 검색어를
    만드는 데 쓰이므로, 숫자와 실험 설명이 섞이면 검증이 엉뚱해진다.
    """
    start = min(effect[0], target[1]) if target else effect[0]
    # 대상이 표현 뒤에 있으면("개선하고 면역 기능") 대상까지 담아야 뜻이 통한다.
    end = max(effect[1], target[1] + len(target[0])) if target else effect[1]
    # 효능 표현이 든 어절 끝까지 늘린다.
    while end < len(sentence) and not sentence[end].isspace() and sentence[end] not in _STATEMENT_STOP:
        end += 1

    text = " ".join(sentence[start:end].split()).strip(" ,·")
    if len(text) > _MAX_EFFECT_TEXT and target is not None and target[1] > start:
        text = " ".join(sentence[target[1]:end].split()).strip(" ,·")
    return text[:_MAX_EFFECT_TEXT].strip(" ,·")


# ─────────────────────────────────────────────────────────────
# 알려진 한계 — 발표 자료 문구 수정 판단의 근거
# ─────────────────────────────────────────────────────────────
#
# 잡히는 문장
#   · 한 문장에 성분명과 효능 대상, 효능 표현이 함께 있는 경우
#     "홍삼이 면역력에 도움이 된다", "냉동 블루베리가 당뇨를 완치시킨다"
#   · 사전에 등록된 다른 표기로 부른 경우
#     "6년근 홍삼", "유산균", "커큐민"
#
# 새는 문장
#   1. 성분과 효능이 다른 문장에 흩어진 경우
#      "제가 매일 먹는 게 있어요. 그게 홍삼입니다. 이걸 먹고 혈압이 내려갔어요."
#   2. 대명사로 성분을 지칭한 경우
#      "이걸 드시면 낫습니다" — 성분명이 문장에 없어 사전 매칭이 실패한다
#   3. 비유·간접 표현
#      "혈관이 뻥 뚫린다", "몸이 젊어진다" — 효능 대상 목록에 없다
#   4. (해결됨) 부정·반박 문장을 주장으로 오인
#      rules/claim_patterns.yaml의 부정_표현으로 걸러 낸다. 부정 표현이 있는
#      문장은 주장으로 읽지 않는다. 실제 블로그 글의 "만병통치약은 아니며",
#      "그건 과장입니다", "암이 낫는다는 얘기가 절대 아니에요"가 모두 잡힌다.
#      대가가 있다. 부정 표현이 섞인 문장에서는 진짜 주장도 놓친다.
#      오판보다 판정 보류가 안전하다는 원칙에 따라 이 방향을 택했다.
#
#   5. 문장 부호가 없는 자막
#      전체가 한 문장이 되어 멀리 떨어진 성분과 효능이 짝지어진다
#
# 4번이 가장 위험하다. 판정 방향이 반대로 뒤집히기 때문이다.
# 보수적 기본값 원칙과도 충돌한다. 판정 보류가 아니라 오판이다.
