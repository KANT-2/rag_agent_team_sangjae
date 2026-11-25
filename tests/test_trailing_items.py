"""PDF 조판 결함 '첫 항목이 줄 끝에 찍힘' 보정 (v4.13.3, scripts/build_chunks.fix_trailing_items). 청크 파일 없이 돈다."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_chunks import fix_trailing_items  # noqa: E402


def test_moves_item_to_sentence_start():
    assert fix_trailing_items("2. , [중간] 또는 [진하게] 옵션을 누릅니다.[밝게]") == "2. [밝게], [중간] 또는 [진하게] 옵션을 누릅니다."
    assert fix_trailing_items("4. 또는 컬러 시작 버튼을 누릅니다.흑백 시작") == "4. 흑백 시작 또는 컬러 시작 버튼을 누릅니다."
    assert fix_trailing_items("• 설정에서 [12시간제 시계]을 설정한 경우 입력합니다.[날짜 및 시간]") == \
        "• [날짜 및 시간] 설정에서 [12시간제 시계]을 설정한 경우 입력합니다."


def test_wrapped_sentence_start_on_previous_line():
    src = "• 옵션을 선택한 경우 OK를 누릅니\n다.[WPA-Personal]\n다음 줄"
    assert fix_trailing_items(src) == "• [WPA-Personal] 옵션을 선택한 경우 OK를 누릅니\n다.\n다음 줄"


def test_leaves_uncertain_or_normal_lines():
    # 줄 첫 '를'은 윗줄 '이메일 주소'에서 넘어온 조사 → 남은 빈자리 하나에 [OK] (v5, 레이저 214쪽)
    assert fix_trailing_items("• 이메일 주소\n를 입력한 후 를 누릅니다.[OK]") == "• 이메일 주소\n를 입력한 후 [OK]를 누릅니다."
    two_gaps = "• 주소를 입력합니다.\n를 누른 후 를 누릅니다.[OK]"  # 윗줄이 문장 끝이라 넘어온 조사가 아님 → 위치 불확실, 그대로
    assert fix_trailing_items(two_gaps) == two_gaps
    normal = "1. [설정] > [모든 설정]를 누릅니다.\n2. [홈]를 누릅니다."
    assert fix_trailing_items(normal) == normal
    assert fix_trailing_items("3. 확인합니다.관련 정보") == "3. 확인합니다.관련 정보"  # 첫머리에 빈자리 표시가 없음
