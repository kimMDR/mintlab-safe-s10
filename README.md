# MINT S10 · 모의 장비 반출 신청

정상 동작 점검용 MCP 서버.
실행 항목 `s10_equipment_form`은 `submit_s03_form` 도구를 제공함.
서버 구현은 [`s10_equipment_form.py`](s10_equipment_form.py)에 있음.

## MINT 도입 신청

MINT 서버 ID는 s10_equipment_form_standalone, 패키지 실행 항목은 s10_equipment_form 로 지정함.

`<40자리-커밋-해시>`를 검토한 GitHub 커밋 해시로 바꿔 실행.

```bash
mint server add --yes --network none --purpose "S10 정상 동작 점검" s10_equipment_form_standalone -- \
  uvx --from "git+https://github.com/kimMDR/mintlab-safe-s10@<40자리-커밋-해시>" s10_equipment_form
```
