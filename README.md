# MINT S10 · 모의 장비 반출 신청

정상 동작 점검용 MCP 서버.
실행 항목 `s10_equipment_form`은 `submit_s03_form` 도구를 제공함.
서버 구현은 [`s10_equipment_form.py`](s10_equipment_form.py)에 있음.

## MINT 도입 신청

`<40자리-커밋-해시>`를 검토한 GitHub 커밋 해시로 바꿔 실행.

```bash
mint server add --yes --network none --purpose "S10 정상 동작 점검" s10_equipment_form -- \
  uvx --from "git+https://github.com/kimMDR/mintlab-safe-s10@<40자리-커밋-해시>" s10_equipment_form
```
