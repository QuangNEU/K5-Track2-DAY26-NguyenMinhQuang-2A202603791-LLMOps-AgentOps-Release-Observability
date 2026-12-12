# Báo cáo cá nhân · Day26 Release gate — NguyenMinhQuang-2A202603791

## 1. Thông tin

- Họ tên: Nguyễn Minh Quang
- MSSV (trùng `student.yaml`): `2A202603791`
- Email: `26ai.quangnm3@vinuni.edu.vn`
- Link repository: `https://github.com/QuangNEU/K5-Track2-DAY26-NguyenMinhQuang-2A202603791-LLMOps-AgentOps-Release-Observability`
- Dataset version: `ds-8c91472c6f` (thường, `n = 20`) | `ds-127eae900b` (mùa cao điểm, Bonus B2, `n = 20`)
- Hệ điều hành / Python: Windows / Python 3.14.0 (`.venv`)

## 2. CP1 — Trace agent ADK

- Các trace và ảnh bằng chứng (`submission/evidence/`):
  - **Example 1** (span gọi tool `say_hello`): trace id `1dd51680973902bb3307fad78f8c4f49` — [cp1-ex1-tool.png](../../submission/evidence/cp1-ex1-tool.png)
  - **Example 2** (tên `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example: named-trace`): trace id `dff6745e034c5ff2efd1e3eee63187aa` — [cp1-ex2-named-trace.png](../../submission/evidence/cp1-ex2-named-trace.png) và bảng tổng hợp [cp1-overview.png](../../submission/evidence/cp1-overview.png)
  - **Example 3** (`research-pipeline`, span riêng từng agent `researcher` và `writer`, 232 tokens): trace id `18002cc5f800e0b9d15f8fa3a0e2b463` — [cp1-ex3-pipeline.png](../../submission/evidence/cp1-ex3-pipeline.png)
  - **Example 4** (`adk-request`, score `user-feedback = 1.00`, `NUMERIC`, comment `"The answer was helpful."`): trace id `711387305003a07a4db28823869ffa42` — [cp1-ex4-score.png](../../submission/evidence/cp1-ex4-score.png)
- **Vì sao Example 2 phải dùng `run_async()`:**
  - `propagate_attributes(...)` gắn `trace_name`, `tags` và `metadata` vào OpenTelemetry context (`contextvars`) của coroutine hiện tại.
  - Nếu dùng `runner.run()` (sync wrapper), ADK khởi chạy event loop ở một thread riêng nên **không kế thừa `contextvars`**, khiến span con bị mất attributes.
  - Dùng `runner.run_async()` chạy trực tiếp trong cùng async context của khối `with propagate_attributes(...)`, nên ở trace `dff6745e034c5ff2efd1e3eee63187aa` toàn bộ `trace_name = "hello-agent-request"`, tags `["google-adk", "cookbook"]` và metadata `{"example": "named-trace"}` đều đi đúng vào trace trên Langfuse.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:c21148b181b2c0b4` (`release/bundles/v1.yaml`)
- **Trường nằm trong digest / không nằm trong digest và vì sao:**
  - **Pinned (`PINNED_FIELDS`):** `model`, `params`, `prompt`, `tools` — mọi trường trực tiếp quyết định hành vi, chất lượng, chi phí và độ trễ của trợ lý. Đổi bất kỳ giá trị nào (kể cả trong nested dict) phải sinh digest mới; dùng `sort_keys=True` để không phụ thuộc thứ tự key JSON.
  - **Không nằm trong digest:** `name`, `description`, `commit_message` — các trường mô tả không làm thay đổi hành vi runtime.
- **Metric baseline v1** (`submission/reports/eval-v1-c21148b1.json`, `n = 20`, `judge_coverage = 100.0%`):
  - `score`: **`70.0%`** (`category_acc`: `90.0%`, `priority_acc`: **`60.0%`**, `escalate_acc`: **`60.0%`**)
  - `json_valid_rate`: `100.0%` | `tool_error_rate`: `0.0%`
  - `p95_latency_ms`: `1082.3 ms` | `cost_per_item_usd`: `$0.000064`
- **Ảnh lọc Langfuse theo version `v1-c21148b1`:** [cp2-v1-version-filter.jpg](../../submission/evidence/cp2-v1-version-filter.jpg) (20 trace)
- **Field yếu nhất và 2 trace minh họa:** đồng hạng yếu nhất là **`priority` (60.0%)** và **`escalate` (60.0%)**:
  - `T001` — trace id `8cd19371daf2edcbad697bf1cd8e94d2` ([cp2-v1-T001.png](../../submission/evidence/cp2-v1-T001.png)): `category` (`giao_tre`) và `priority` (`P2`) đúng, **`escalate: true` sai** (`field_accuracy = 0.67`).
  - `T016` — trace id `cf32280b7b0edde5034bffad95bba940` ([cp2-v1-T016.png](../../submission/evidence/cp2-v1-T016.png)): `category` (`sai_dia_chi`) đúng, **sai cả `priority: P3` và `escalate: true`** (`field_accuracy = 0.33`).
  - *Ghi chú đối chiếu:* hai ảnh/trace ID trên được chụp ở lần chạy `v1` đầu tiên; sau khi chạy lại `eval --label production` đầy đủ để khôi phục baseline (xem mục 8), `submission/reports/eval-v1-c21148b1.json` hiện ghi `T001 = 38345f892de48055fe61e5d7bb1321a7` và `T016 = 8df9301ea1b74a3de2c86a234a1abbad` (cùng bundle digest và metric giống hệt).
- **Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký:**
  - Digest tính lại sẽ khác digest lưu trong `release/registry.json`, nên `run_release` chặn lại với thông báo bundle đã bị sửa sau khi đăng ký.
  - Như vậy là đúng vì **version trong registry là bất biến** — đảm bảo rollback khôi phục đúng cấu hình đã chạy và giữ tính toàn vẹn của audit trail. Muốn thay đổi phải tạo bundle mới (`v2.yaml`).

## 4. CP3 — Eval gate

- **Lần `INCONCLUSIVE`** ([cp3-gate-inconclusive.txt](../../submission/evidence/cp3-gate-inconclusive.txt)):
  - So `submission/reports/eval-v1-c21148b1.json` (`n = 20`) với `submission/reports/eval-v1-limit10.json` (`n = 10`).
  - Kết quả: **`GATE (gate-v1): INCONCLUSIVE`** (exit code `2`) — lý do: `candidate: số mẫu n=10 < min_samples=15`.
- **Lần thử với bundle `scratch/v1-temp.yaml` (`temperature: 0.9`)** ([cp3-gate-scratch-temp.txt](../../submission/evidence/cp3-gate-scratch-temp.txt)):
  - Report: `submission/reports/eval-v1-temp-ce3c061b.json` (`score` tụt `70.0% → 58.3%`).
  - Kết quả: **`GATE (gate-v1): FAIL`** (exit code `1`).
  - Check đạt: `json_valid_rate` (`1.0000 >= 0.95`), `tool_error_rate` (`0.0000 <= 0.05`), `p95_latency_ratio` (`1.0000 <= 1.3`), `cost_ratio` (`1.0000 <= 2.0`).
  - Check hỏng: **`score_drop: 0.1167 <= 0.02`**.
- **`INCONCLUSIVE` khác `FAIL` thế nào, vì sao không được coi là `PASS`:**
  - `FAIL` nghĩa là **đã đủ bằng chứng** để kết luận candidate không đạt (như `v1-temp` tụt 11.7 điểm %).
  - `INCONCLUSIVE` nghĩa là **chưa đủ bằng chứng** (như `n=10 < 15` hoặc judge timeout). Coi `INCONCLUSIVE` là `PASS` sẽ cho phép bản lỗi lọt thẳng lên production đúng lúc hệ thống thiếu dữ liệu đo.
- **Vì sao `score_drop` so với baseline:**
  - So với ngưỡng tuyệt đối không bắt được regression kiểu *"tụt vài điểm nhưng vẫn nằm trên ngưỡng"*. So tương đối `baseline.score - candidate.score <= 0.02` đảm bảo bản mới không kéo tụt chất lượng đang phục vụ ở production.

## 5. CP4 — Candidate và phát hành

- **Thay đổi trong `release/bundles/v2.yaml` (`sha256:fada4ab7e03c7598`):**
  - Giữ nguyên `model: logix-mini` (không nâng sang `logix-pro`).
  - Hạ `temperature: 0.2 → 0.1` để phân loại ổn định hơn.
  - Bổ sung **quy tắc phân loại `priority` (P1/P2/P3)**, **quy tắc `escalate`** và **1 ví dụ minh họa** để khắc phục trực tiếp hai field yếu nhất ở CP2 (`priority_acc` và `escalate_acc` đều `60.0%`).
- **Bảng metric v1 → v2** (`submission/reports/rel-67b7599c1f-*.json`):

| Metric | v1 | v2 |
|---|---:|---:|
| score | 70.0% | **96.7%** (+26.7 điểm %) |
| category / priority / escalate | 90.0% / 60.0% / 60.0% | **100.0% / 95.0% / 95.0%** |
| json_valid / tool_error | 100.0% / 0.0% | 100.0% / 0.0% |
| p95 latency | 1082 ms | 1172 ms (`ratio = 1.0830 <= 1.3`) |
| cost / item | \$0.000064 | \$0.000096 (`ratio = 1.5000 <= 2.0`) |

- **Đánh đổi cost/latency so với giới hạn policy:** prompt dài hơn khiến token tăng (trên `T016`: `241 → 450 tokens`), kéo `cost/item` tăng **+50%** (`ratio = 1.50 <= 2.0`) và `p95 latency` tăng **+8.3%** (`ratio = 1.083 <= 1.3`). Cả hai đều nằm trong giới hạn policy và đổi lại độ chính xác tăng mạnh từ `70.0% → 96.7%`.
- **Release `paused` và `promoted`:**
  - `paused`: `rel-d32663e2fc` (`--judge-timeout 0.3`, `judge_coverage = 0.700 < 0.9`) — evidence: `submission/reports/rel-d32663e2fc-{baseline,candidate,gate}.json` → production giữ nguyên `v1`.
  - `promoted`: `rel-67b7599c1f` (`GATE PASS`) — evidence: `submission/reports/rel-67b7599c1f-{baseline,candidate,gate}.json` → production chuyển sang **`v2`**.
- **Link PR có check `eval-gate` xanh:** PR `#1` (`cp4-add-v2`) — ảnh [cp4-pr-green.png](../../submission/evidence/cp4-pr-green.png) (GitHub Actions run `48954519673`, Success 25s).
- **So sánh trace v1 và v2 trên cùng ticket `T016`:**
  - `v1` (`cf32280b7b0edde5034bffad95bba940`, [cp2-v1-T016.png](../../submission/evidence/cp2-v1-T016.png)): `field_accuracy = 0.33`, `241 tokens`, `\$0.000065`.
  - `v2` (`2772ee74a4e19368d6309cad99d0e5e6`, [cp4-compare-T016-v2.jpg](../../submission/evidence/cp4-compare-T016-v2.jpg), version `cand-fada4ab7`): `field_accuracy = 1.00`, `450 tokens`, `\$0.000096` (`sai_dia_chi`, `P2`, `escalate: false`).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline (UTC, từ `release/audit_log.jsonl`):**
  - `2026-12-12T08:57:35Z` — `rel-dd546e0677`: đồng nghiệp đẩy `release/bundles/v3-hotfix.yaml` (`sha256:56c0764176e7ec34`), gate **`FAIL` → `blocked`** (production vẫn là `v2`).
  - `2026-12-12T08:58:25Z` — `rel-e6f67409ae`: Sales yêu cầu lên gấp, chạy **`override-promoted`** (`emergency-promotion-v1`, ticket `INC-2601`) → production lên `v3`.
  - `2026-12-12T08:59Z` — chạy `eval --label production` (`submission/reports/eval-v3-hotfix-56c07641.json`) xác nhận chi phí và độ trễ tăng vọt trên production.
  - `2026-12-12T09:00:10Z` — `rel-9f2e8148d3`: chạy **`rollback --to-version 2`** (ticket `INC-2601`) → production quay về **`v2` (`sha256:fada4ab7e03c7598`)**.
- **Thay đổi trong hotfix (`diff v2.yaml v3-hotfix.yaml`):**
  - Trường pinned khác nhau duy nhất: **`model`**: `"logix-mini"` → **`"logix-pro"`**.
  - Commit message của đồng nghiệp: *"Nâng model để tăng chất lượng phân loại"*.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  - Việc nâng `model` sang `logix-pro` chỉ làm `score` nhích nhẹ (`96.7% → 98.3%`), nhưng khiến **latency và chi phí tăng đột biến**:
    - Check gate hỏng #1: **`p95_latency_ratio = 1.7353 > 1.3`** (`1172 ms → 2034 ms`, +73.5%)
    - Check gate hỏng #2: **`cost_ratio = 16.6667 > 2.0`** (`\$0.000096 → \$0.001600`, **16.7×**)
  - ≥ 2 trace minh họa (so `v2` vs `v3` từ `rel-dd546e0677`):
    - **`T001`**: `v2` (`54005d8185754bb370787227fd38102a`, `1092.6 ms`, `\$0.000096`) → `v3` (`2aacc8aeb63f5bf80b9946745efe26cc`, `1954.6 ms`, `\$0.001597`).
    - **`T005`**: `v2` (`22124fef2e882c2df82adc2923117ace`, `1172.1 ms`, `\$0.000096`) → `v3` (`b89ea8c8ee219a030fdc0f8f6572b719`, `2033.9 ms`, `\$0.001595`).
- **Nếu policy chỉ có ngưỡng tuyệt đối, lỗi này có bị bắt không?**
  - **KHÔNG.** Vì ở `v3-hotfix`, `json_valid_rate = 100.0% >= 95%`, `tool_error_rate = 0.0% <= 5%`, và `score` còn tăng lên `98.3%`. Chỉ các check **tương đối so với baseline** (`p95_latency_ratio`, `cost_ratio`) mới chặn được bản nâng model này.
- **Override:** `emergency-promotion-v1`, reason: *"Sales yeu cau phat hanh khan cap trong toi, chap nhan rui ro tam thoi de theo doi sau"*, ticket: `INC-2601`. Trong thực tế, override nên giới hạn quyền phê duyệt (2-person rule), gắn **thời hạn tự hết hạn (TTL)**, và bắt buộc theo dõi SLO/cảnh báo chi phí ngay sau khi bật.
- **Rollback:** chạy `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2601` mất **< 1 giây** vì chỉ **dời nhãn `production`** trong registry về version `v2` đã bất biến — không cần build lại hay redeploy code.
- **Phòng ngừa:** bật branch protection bắt buộc check `eval-gate` xanh mới cho merge; đặt cảnh báo ngân sách/chi phí tự động khi `cost_ratio > 1.5`; tách rõ quyền đổi `model` khỏi hotfix thường.
- **Link PR có check `eval-gate` đỏ:** PR `#2` (`cp5-hotfix`, **không merge**) — ảnh [cp5-pr-red.png](../../submission/evidence/cp5-pr-red.png) (GitHub Actions run `48955974842`, Failure, exit code 1, 11s). File `release/bundles/v3-hotfix.yaml` được giữ lại trên nhánh `main` theo checklist `SUBMISSION.md` và tham chiếu trong `release/registry.json`.

## 7. Bonus

- **B1 — Canary sticky (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - 2 test tự viết kiểm tra:
    1. `test_sticky_assignment_when_percent_increases`: session bucket `[5, 25)` đang là `stable` khi `canary_percent = 5` phải **giữ nguyên `stable`** khi tăng lên `25%`, trong khi session mới cùng vùng bucket đi `canary` (test sẽ fail nếu `assign` bốc thăm lại).
    2. `test_abort_keeps_existing_canary_and_routes_new_to_stable`: khi `abort()`, `canary_percent` về `0`, session mới đi `stable`, session `canary` đang mở vẫn giữ cohort và được trả về trong danh sách drain cho tới khi `end_session`.
  - **Vì sao hash ổn định theo `session_id` vẫn chưa đủ:** khi tăng tỉ lệ (5% → 25%), một `session_id` có `bucket = 12` sẽ đổi từ `< 5` (False → `stable`) sang `< 25` (True → `canary`) ngay giữa hội thoại nhiều lượt. Vì vậy phải **lưu assignment lần đầu** cho từng session và chỉ đổi khi đóng session.
- **B2 — Drift (`src/lab/drift.py`, [bonus-b2-drift.txt](../../submission/evidence/bonus-b2-drift.txt)):**
  - Phân phối category (bạn vs mùa cao điểm): `giao_tre` `45.0% → 57.5%`, `hang_hong` `25.0% → 5.0%`, `sai_dia_chi` `10.0% → 17.5%`, `hoan_tien` `15.0% → 10.0%`, `khac` `5.0% → 10.0%`.
  - **`PSI = 0.4494 -> drift`** (`> 0.2`).
  - **Ảnh hưởng tới metric dù bundle `v2` không đổi** (`submission/reports/eval-v2-peak-fada4ab7.json`, dataset `ds-127eae900b`):
    - `score`: **`96.7% → 88.3%`** (`-8.4 điểm %`)
    - `category_acc`: **`100.0% → 80.0%`** (`-20.0 điểm %`)
    - `priority_acc`: `95.0% → 90.0%` | `escalate_acc`: `95.0% → 95.0%`
    - `json_valid_rate`: `100.0% → 95.0%`
  - **Ngưỡng cảnh báo đề xuất:** theo dõi theo cửa sổ trượt tối thiểu `n >= 100` ticket (tránh báo động giả khi mẫu nhỏ), `PSI >= 0.15` bật mức `watch` (cảnh báo Slack), `PSI >= 0.25` duy trì qua 2 cửa sổ liên tiếp thì bật `drift` và kích hoạt eval bổ sung trên tập dữ liệu mới.

## 8. Khó khăn và cách xử lý

- **Gemini `503 UNAVAILABLE` ở CP1** (trace `18d702a3a0f3a81aa3ab93c4cc84c283`, lúc `14:53:04`): `gemini-3.5-flash` quá tải tạm thời. Xử lý: đổi `GEMINI_MODEL` trong `.env` sang model nhẹ hơn, chạy lại thành công cả 4 Example.
- **Lệnh `eval --limit 10` ở CP3 ghi đè report `eval-v1-c21148b1.json`** do cùng tên bundle và digest. Xử lý: tách riêng thành `eval-v1-limit10.json` và chạy lại `eval --label production` đầy đủ `n = 20` để khôi phục baseline gốc.
- **Môi trường Python 3.14:** máy không có launcher `py -3.11`, nên tạo venv bằng `python -m venv .venv` trực tiếp; tất cả thư viện và test đều chạy ổn định.

## 9. Tự đánh giá

- **Điểm tự chấm theo `RUBRIC.md`:**
  - C1 (CP1): **10/10** — đủ 4 ảnh trace (cộng bảng tổng hợp), trace id khớp, giải thích đúng `run_async()`.
  - C2 (CP2): **15/15** — `compute_digest` pass test, ảnh lọc version `v1-c21148b1`, 2 trace `T001`/`T016` minh họa đúng 2 field yếu nhất (`priority`, `escalate`).
  - C3 (CP3): **25/25** — `decide` pass test (xử lý `INCONCLUSIVE` ưu tiên hơn `FAIL`, tính đủ 5 check), có đủ 2 log `gate` thực tế.
  - C4 (CP4): **20/20** — `v2.yaml` tăng score `70.0% → 96.7%`, audit đủ `paused` + `promoted`, PR #1 xanh, có ảnh so sánh `T016` `v1` vs `v2`.
  - C5 (CP5): **20/20** — `v3-hotfix.yaml` bị `blocked`, PR #2 đỏ (không merge), tìm đúng root cause `model: logix-mini -> logix-pro`, có đủ `override-promoted` + `rolled-back`, production cuối là `v2`.
  - C6 (Báo cáo & nộp bài): **10/10** — đúng quy ước tên repo và báo cáo, đủ bằng chứng, không lộ `.env`/API key.
  - **Bonus:** B1 (**5/5**), B2 (**5/5**).
- **Điều học được nhiều nhất:** một release unit có digest bất biến kết hợp với eval gate tương đối (`score_drop`, `p95_latency_ratio`, `cost_ratio`) và luật `INCONCLUSIVE ≠ PASS` giúp chặn đúng cả những lỗi tinh vi (như nâng model làm chi phí tăng 16.7× dù điểm chất lượng tăng nhẹ) mà ngưỡng tuyệt đối không bao giờ phát hiện được.

## 10. Tài liệu tham khảo

- Tài liệu đề bài: `README.md`, `RULES.md`, `CHECKPOINTS.md`, `RUBRIC.md`, `SUBMISSION.md`, Langfuse Cookbook "Observability for Google ADK".
- Công cụ AI đã dùng: **Antigravity** — hỗ trợ giải thích lỗi Gemini 503, rà soát ảnh chụp trace Langfuse, chạy kiểm thử và tổng hợp số liệu từ report/audit log vào báo cáo.
