# SARIDPOL VISTA

**Value Intelligence, Structure, Timing & Allocation**

> Understand the Market. Validate the Structure. Control the Risk.

**ภาษา / Language:** ภาษาไทย (`README.th.md`) | [English (`README.md`)](README.md)

---

## 1. ภาพรวมโครงการ (Project Overview)

**SARIDPOL VISTA** คือระบบวิเคราะห์และวางแผนการเทรดเชิงปริมาณ (Quantitative Trading Intelligence) ที่มี **เป้าหมายผลิตภัณฑ์สุดท้ายคือ MetaTrader 5 Expert Advisor (`.mq5` / `.ex5`)** ที่คอมไพล์ด้วย MetaEditor จริง และสามารถส่งคำสั่งซื้อขาย ปรับแก้ และปิดสถานะผ่าน MT5 ได้จริงภายใต้การควบคุมความเสี่ยงและการอนุญาตโดยชัดแจ้งจากเจ้าของโครงการ (สถานะปัจจุบัน `0.3.1` ยังไม่มีไฟล์ `.mq5`/`.ex5`) โดยระบบจะวิเคราะห์บริบทตลาดให้ครบถ้วนก่อนสร้าง Setup เสมอ

หลักการตัดสินใจหลัก:

- Context Before Signal — เข้าใจบริบทตลาดก่อนสร้างสัญญาณ
- Value Before Directional Commitment — ประเมินความคุ้มค่า (Value) ก่อนเลือกทิศทาง
- Structure Before Entry — ยืนยันโครงสร้างราคาก่อนเข้าเทรด
- Location Before Execution — ตรวจสอบโซนราคาที่มีความได้เปรียบก่อนดำเนินการ
- Confirmation Before Commitment — รอการยืนยันจากแท่งเทียนที่ปิดแล้ว
- Risk Before Position Sizing — ควบคุมความเสี่ยงก่อนคำนวณขนาดสถานะ
- Evidence Before Optimization — ต้องมีหลักฐานการทดสอบก่อนปรับจูนพารามิเตอร์

ระบบต้องไม่สร้างสัญญาณจากอินดิเคเตอร์เพียงตัวเดียว การตัดสินใจทุกครั้งต้องมีเหตุผลเป็นลายลักษณ์อักษร (ไทย/อังกฤษ) มี Timestamp และมี Audit Trail ตรวจสอบได้

## 2. สถานะปัจจุบัน (Current Status)

| รายการ | สถานะปัจจุบัน |
|---|---|
| เวอร์ชัน (Version) | `0.3.1` (PHASE 2 + audit remediation; R01-R07.1 แก้ไขเฉพาะเอกสาร, CI, SBOM และ hygiene tests) |
| เฟสการพัฒนา (Development phase) | **PHASE 2 — Core Intelligence (เสร็จสมบูรณ์และปิดประเด็น Audit แล้ว)** |
| เฟสถัดไป (Next phase) | PHASE 3 — Entry & Risk (**ยังไม่เริ่มพัฒนา**; Milestones A–E มุ่งสู่ต้นแบบ MT5 Strategy Tester ให้เร็วที่สุด: `docs/delivery-acceleration-plan-r07-1.md`) |
| เป้าหมายผลิตภัณฑ์สุดท้าย | **MT5 Expert Advisor (`.mq5` / `.ex5`)** ที่ส่งคำสั่งซื้อขายและบริหารสถานะได้จริง (**ยังไม่ได้สร้าง**) |
| Branch หลัก | `main` |
| โค้ดที่ใช้งานได้จริง | Engines 01-05, Strict Config Loader, `BarStore`, `vista` CLI (ยังไม่มี `.mq5`/`.ex5`) |
| Live trading | **ยังไม่ได้พัฒนาในเฟสปัจจุบัน ปิดเป็นค่าเริ่มต้นจนกว่าจะผ่าน Milestone E และเจ้าของโครงการอนุญาตโดยชัดแจ้ง** |
| Commit ล่าสุดบน `main` (ก่อน R07.1) | `34807820d9467c2d4d93f4916ea8b0b4755a60d0` (เอกสาร R07 และ README สองภาษา; Commit หนึ่งไม่สามารถฝัง SHA ของตัวเองไว้ข้างในได้) |
| Commit ล่าสุดที่แก้ Source Code (`src/`) | `96829e30b5737f7173bef436fdde34473dca0f57` (PHASE 2 audit remediation F-01..F-06; `src/` ไม่มีการเปลี่ยนแปลงหลังจากนั้น) |
| Commit ล่าสุดที่แก้ Supply Chain / Sanitizer | `c47cd1def69a5469a4534426d72fb8ca81b9531e` (R02 F-07 sanitizer และ hygiene tests; ไม่แก้ `src/`) |
| Clean-clone Test ล่าสุด | `c47cd1def69a5469a4534426d72fb8ca81b9531e` — **PASS** เมื่อ `2026-12-12T16:17+07:00` (150 tests, 0 failures, coverage 91%); ไม่ได้รันซ้ำใน Commit เอกสารล้วน ดูรายละเอียดใน `docs/dev-environment.md` |
| GitHub Actions CI ล่าสุดที่ยืนยันแล้ว | `.github/workflows/ci.yml`, Python 3.11: run `48973413557` **`success`** บน `3480782` (เอกสาร R07; ก่อนหน้า: `48972071844` บน `05b2346`, `48967670967` บน `bad2bab`, `48958345400` บน `76a9fcd`, `48957544765` บน `de06b442`, `48956967949` บน `22aad89`, `48956842212` บน `c47cd1d`) |
| แผนส่งมอบและ Handover (R07.1) | `docs/delivery-acceleration-plan-r07-1.md`, `docs/handover-r07-1.md` (Milestones A–E) |
| การตัดสินใจของเจ้าของโครงการ | `docs/phase-3-owner-decision-brief-r07.md` (`DEC-01`–`DEC-06` **OWNER DECISION REQUIRED**) |
| SBOM และ License Inventory | CycloneDX 1.6 JSON (`sbom/saridpol-vista.cdx.json`) และ License Inventory ที่ Sanitize แล้ว (`sbom/dependency-licenses.json` ผ่าน `scripts/sanitize_sbom.py`) |
| Branch Protection บน `main` | ยังไม่ได้ตั้งค่า (`HTTP 404: Branch not protected`, `rulesets: []`) — มีคำแนะนำใน `CHANGELOG.md` และ `DEC-05` รอการตัดสินใจจากเจ้าของโครงการ |
| อัปเดตล่าสุด | 2026-12-12T19:34:45+07:00 (Asia/Bangkok) |

> ขณะนี้มีเฉพาะ **Engines 01-05** พร้อมชุดทดสอบจริง ส่วน **Engines 06-08**, `SetupOrchestrator`, SQLite persistence, Backtest Engine, Dashboard และ Broker Adapter **ยังไม่ถูกพัฒนา** เอกสารนี้รายงานเฉพาะพฤติกรรมที่มีการทดสอบยืนยันแล้วเท่านั้น

## 3. ฟีเจอร์ที่พัฒนาและทดสอบแล้ว (Implemented Features)

พัฒนาและมี Unit Tests รองรับในเวอร์ชัน `0.3.1`:

- **Shared Errors:** `ConfigError`, `DataIntegrityError` (`src/saridpol_vista/errors.py`)
- **Market Data Models:** `Bar`, `Session`, `SymbolSpec` พร้อมการตรวจความถูกต้องของ OHLC และ Timestamp อย่างเข้มงวด (`src/saridpol_vista/data/models.py`)
- **Bar Sequence Validation:** ตรวจสอบข้อมูลซ้ำ ช่องว่างของแท่ง (Gap) ลำดับเวลา และการปนกันของ Series
- **Symbol Specification Loader:** โหลดค่าจากไฟล์ YAML โดยไม่ Hardcode ค่าของโบรกเกอร์ในโค้ด
- **Closed-Bar Store (`BarStore`):** เก็บเฉพาะแท่งที่ปิดแล้ว พร้อมนโยบายจัดการข้อมูลซ้ำ ป้องกัน Gap และจำกัดขนาดหน่วยความจำ
- **Strict Configuration Loader:** แจ้ง Error เมื่อพบ Key ที่ไม่รู้จัก ตรวจชนิด/ช่วงค่า ตรวจความสัมพันธ์ข้ามฟิลด์ บล็อกโหมด `live` และสร้าง SHA-256 `config_hash`
- **Indicator Core:** ATR (Wilder), EMA (Incremental), Session VWAP, Anchored VWAP (AVWAP), VWAP slope, Heikin-Ashi (ทั้ง `synthetic` และ `raw_close` seed), Momentum และ Persistence
- **Engine 05 — Candle & Momentum:** คุณลักษณะ Heikin-Ashi, อัตราส่วนเนื้อแท่ง/ไส้แท่ง, Momentum, การนับแท่งต่อเนื่อง และ Persistence
- **Engine 02 — Market Value:** Session/Anchored VWAP, VWAP slope, การยอมรับ/ปฏิเสธมูลค่า, การเคลื่อนตัวของมูลค่า, ค่า `VAS` ในช่วง `[-1, +1]` แยกจากค่า `acceptance` (ไม่มีเครื่องหมาย) และ `directional_bias` พร้อมตรวจและปรับฐานน้ำหนัก
- **Engine 03 — Structural Intelligence:** ตรวจจับ Swing พร้อม `confirmation_time`, ป้าย `HH/HL/LH/LL`, `BOS`, `CHOCH`, `SWEEP`, `WICK_BREAK`, `FAILED_BREAK`, โครงสร้างหลักและ `parent_leg` (`ImpulseLeg`) พร้อม `swing_id`, กฎ Invalidation และ State Machine ที่ยืนยันจากลำดับ Swing ปัจจุบันเท่านั้น (ไม่มี Look-ahead)
- **Engine 01 — Market Regime:** จำแนก `trend_up`/`trend_down`, `range`, `transition`, `volatility_expansion`, `abnormal` โดยต้องมีหลักฐานเห็นพ้องอย่างน้อย `min_evidence_families` (ค่าเริ่มต้น 3 กลุ่ม), ใช้ `EMA 200` เป็นตัวกรองเทรนด์มหภาค และตรวจความผิดปกติของ Spread เทียบกับค่ามัธยฐานแยกจาก ATR
- **Engine 04 — Location Intelligence:** Fibonacci retracement/extension, Adaptive pullback zone, Structure zone และ Invalidation zone โดยแยกบทบาทชัดเจน (`entry_candidate`, `target_projection`, `invalidation_risk`, `reference`) และยึดจุดอ้างอิงจาก `parent_leg` ที่ผ่านการตรวจสอบจาก Engine 03 เท่านั้น
- **Crypto 24/7 Session Model:** รองรับตลาดที่เทรดตลอดสัปดาห์ด้วย Continuous Session ที่รีเซ็ตวันละครั้งตาม Timezone ที่ระบุ (`BTCUSD` รีเซ็ตที่ 00:00 UTC) โดยยังคงรองรับตลาดหุ้น/ฟอเร็กซ์ที่มีเวลาเปิด-ปิดปกติ
- **Explainability & Determinism:** ทุก Engine คืนค่าเหตุผลทั้งภาษาไทยและอังกฤษ (`Reason`) พร้อม `input_snapshot_id`
- **CLI:** `vista --version`, `vista --check-config PATH`

สรุปผลการแก้ไข Audit รอบ PHASE 2 (`0.3.1`):

| ประเด็น | สถานะ | สิ่งที่แก้ไข |
|---|---|---|
| F-01 BTC 24/7 session VWAP | แก้ไขแล้ว | รองรับ Continuous session พร้อมเวลาและ Timezone รีเซ็ตที่ชัดเจน ไม่มีช่องว่างวันหยุด |
| F-02 การจำแนกโซน Invalidation | แก้ไขแล้ว | เพิ่ม `Zone.role`, whitelist โซนเข้า, `entry_eligible` และกันไม่ให้โซนยกเลิกนับเป็นจุดเข้า |
| F-03 ความสมบูรณ์ของการยืนยันโครงสร้าง | แก้ไขแล้ว | ยืนยันจากคู่ Swing ปัจจุบันเท่านั้น; `BOS`/`CHOCH` อ้างอิง `parent_structure_id` และ `swing_id` |
| F-04 ความสมบูรณ์ของขาแม่ Fibonacci | แก้ไขแล้ว | ใช้ `ImpulseLeg` จาก Engine 03 พร้อมตรวจ ID, ทิศทาง, เวลา, อายุ (`max_leg_age_bars`) และสถานะยกเลิก |
| F-05 การตรวจ Spread ผิดปกติ | แก้ไขแล้ว | รับ `SpreadSnapshot`, เทียบค่ามัธยฐานย้อนหลัง และรายงานข้อมูลขาดเป็น `missing` เสมอ |
| F-06 ความหมายของค่า VAS | แก้ไขแล้ว | แยกค่า `acceptance` ออกจาก `directional_bias` พร้อมตรวจสอบ/ปรับฐานน้ำหนักและเพิ่ม Scenario tests |
| EMA 200 | แก้ไขแล้ว | ใช้เป็นหลักฐาน Macro trend และตัวกรองเทรนด์ระยะสั้นที่สวนทาง |

ความสมบูรณ์ของ Repository (Cleanup R01/R02 — แก้เอกสารและ Supply Chain เท่านั้น ไม่แก้ Logic ของ Engine):

- **GitHub Actions CI:** `.github/workflows/ci.yml` รันชุดทดสอบ Coverage และ CLI smoke tests บน Python 3.11 ทุกครั้งที่ Push ขึ้น `main`
- **CycloneDX 1.6 SBOM:** `sbom/saridpol-vista.cdx.json` สร้างจากสภาพแวดล้อมทดสอบจริง (ตัด URI path ภายในเครื่องออกแล้ว)
- **License Inventory:** `sbom/dependency-licenses.json` จาก `pip-licenses` (ผ่าน `scripts/sanitize_sbom.py` เพื่อลบ path เฉพาะเครื่องและข้อมูล bytecode `.pyc` ที่ดึงมาผิดพลาด)
- **Automated Hygiene Test:** `tests/unit/test_supply_chain.py` จะทำให้ pytest/CI ไม่ผ่านทันทีหากพบ Absolute path เฉพาะเครื่องหลุดเข้าไปใน `sbom/`

เอกสารหลักที่ส่งมอบใน PHASE 1 (เอกสารข้อกำหนดล้วน):

- ข้อกำหนดสถาปัตยกรรมหลัก: `docs/SARIDPOL_VISTA_SPEC_V1.md`
- แผนภาพส่วนประกอบระบบ: `docs/architecture/components.md`
- แผนภาพการไหลของข้อมูล: `docs/architecture/data-flow.md`
- สัญญาอินเทอร์เฟซของ Engines: `docs/engine-interfaces.md`
- นิยาม State Machine: `docs/state-machines.md`
- ข้อกำหนดสูตรคำนวณ: `docs/formula-specification.md`
- โครงสร้าง Config Schema: `docs/config-schema.md`, `configs/default.yaml`
- แผนการทดสอบ: `docs/test-plan.md`
- แผน Benchmark ทรัพยากร: `docs/benchmark-plan.md`
- รายงานตรวจสอบลิขสิทธิ์และ IP: `docs/license-report.md`
- แผนพัฒนาตามเฟส: `docs/roadmap.md`
- ทะเบียนความเสี่ยง: `docs/risk-register.md`

ส่วนที่ **ยังไม่ได้พัฒนา** (วางแผนในเฟสถัดไป — มีเฉพาะเอกสารออกแบบ R06 สำหรับ PHASE 3):

- Entry Intelligence (Engine 06), Objective & Trade Management (Engine 07)
- Portfolio Risk Supervisor (Engine 08) และ SQLite Persistence
- Backtest Engine และ Metrics
- Dashboard และ Paper Trading
- MT5 Broker Adapter

## 4. ภาพรวมสถาปัตยกรรม (Architecture Overview)

ระบบแบ่งเป็น 8 Engines ทำงานแบบ Event-driven บนข้อมูลที่ไม่เปลี่ยนแปลง (Immutable) และแยก Layer ชัดเจน:

```text
Engine 01  Market Regime
Engine 02  Market Value
Engine 03  Structural Intelligence
Engine 04  Location Intelligence
Engine 05  Candle & Momentum Intelligence
Engine 06  Entry Intelligence (Mode A Proactive / Mode B Confirmed)  [PHASE 3 - ออกแบบแล้วใน R06]
Engine 07  Objective & Trade Management                              [PHASE 3 - ออกแบบแล้วใน R06]
Engine 08  Portfolio Risk Supervisor (อำนาจสูงสุดในการอนุมัติ/ปฏิเสธ) [PHASE 3 - ออกแบบแล้วใน R06]
```

ลำดับชั้น: Core Domain -> Data Layer -> Strategy Layer -> Risk Layer -> Execution Layer -> Persistence Layer -> API Layer -> Presentation Layer

**Core Domain จะไม่ import MT5 เด็ดขาด** และต้องทำงานได้ทั้งในโหมด `backtest`, `paper` และ `live` โดยไม่ต้องเชื่อมต่อโบรกเกอร์ ดูรายละเอียดเพิ่มเติมใน `ARCHITECTURE.md` และ `docs/SARIDPOL_VISTA_SPEC_V1.md`

## 5. โครงสร้างไดเรกทอรี (Directory Structure)

```text
SARIDPOL-VISTA/
├── README.md              หน้าแรกของโครงการ (ภาษาอังกฤษ)
├── README.th.md           หน้าแรกของโครงการ (ภาษาไทย)
├── CHANGELOG.md           ประวัติการเปลี่ยนแปลงพร้อมหลักฐานการทดสอบ
├── LICENSE                ลิขสิทธิ์แบบ Proprietary สงวนสิทธิ์ทั้งหมด
├── NOTICE                 ประกาศสิทธิ์และรายการแพ็กเกจบุคคลที่สาม
├── CONTRIBUTING.md        แนวทางการมีส่วนร่วมพัฒนา
├── SECURITY.md            นโยบายความปลอดภัยและความลับ
├── ARCHITECTURE.md        สรุปสถาปัตยกรรมระบบ
├── pyproject.toml         การตั้งค่าแพ็กเกจและเครื่องมือพัฒนา
├── requirements.txt       รายการ Dependencies สำหรับรันและทดสอบ
├── .env.example           ตัวอย่างชื่อตัวแปรสภาพแวดล้อม (ไม่มีค่าความลับ)
├── .gitignore
├── docs/                  เอกสารข้อกำหนด แผนงาน และรายงาน Audit (R05/R06/R07)
│   └── architecture/      แผนภาพสถาปัตยกรรม
├── configs/               ไฟล์ค่าเริ่มต้นและข้อมูลสัญลักษณ์อ้างอิง
├── src/saridpol_vista/    core/ (models, engines, indicators), data/, config/, store/
├── tests/                 ชุดทดสอบ unit + regression สำหรับ Layer ที่พัฒนาแล้ว
├── sbom/                  ไฟล์ SBOM และ License Inventory
├── benchmarks/            โครงร่าง Benchmark (ยังไม่เริ่มรัน)
├── research/              บันทึกงานวิจัยและขั้นตอนเตรียมข้อมูล
├── scripts/               สคริปต์ติดตั้งและ Sanitize SBOM
└── .github/workflows/     เวิร์กโฟลว์ CI (ci.yml, Python 3.11)
```

## 6. เทคโนโลยีที่ใช้ (Technology Stack)

| ด้าน | เทคโนโลยีที่เลือก | สถานะ |
|---|---|---|
| ภาษาโปรแกรม | Python 3.11 | บังคับใช้ |
| การคำนวณเชิงตัวเลข | NumPy, Pandas | ประกาศใน manifest (ใช้งานจริงใน PHASE 4+) |
| ฐานข้อมูล | SQLite | ออกแบบ Schema แล้วใน R06 (พัฒนาใน PHASE 3) |
| การทดสอบ | pytest, pytest-cov | ใช้งานอยู่ |
| การตั้งค่า | PyYAML | ใช้งานอยู่ |
| API / Web | FastAPI, Lightweight web chart | ทางเลือก, PHASE 5 |
| โบรกเกอร์ | MetaTrader5 (เฉพาะ Windows) | PHASE 6 |
| Supply chain | CycloneDX (`cyclonedx-bom`), `pip-licenses` | เครื่องมือตรวจสอบสำหรับพัฒนา ไม่ใช่ Runtime dependency |

ห้ามเพิ่ม Framework อื่นโดยไม่บันทึกเหตุผลเป็นลายลักษณ์อักษรใน `CHANGELOG.md`

## 7. ความต้องการพื้นฐาน (Prerequisites)

- Python 3.11 หรือใหม่กว่า
- Git 2.40 หรือใหม่กว่า
- ระบบปฏิบัติการ: Windows 10/11 สำหรับงานเชื่อมต่อ MT5 (PHASE 6); งานวิจัยและ Backtest รันได้ทุกระบบปฏิบัติการ
- ทางเลือก: MetaTrader 5 terminal (เฉพาะ PHASE 6)

## 8. การติดตั้ง (Installation)

```bash
git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git
cd SARIDPOL-VISTA
python -m venv .venv
# Windows (Git Bash)
source .venv/Scripts/activate
# Linux / macOS
# source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PHASE 2 มี Engines 01-05 ในรูปแบบ Python library และเครื่องมือ CLI `vista` (`--version`, `--check-config`) ดูวิธีใช้งานในหัวข้อที่ 10

## 9. การตั้งค่าสภาพแวดล้อม (Environment Configuration)

```bash
cp .env.example .env
```

กรอกค่าในไฟล์ `.env` บนเครื่องของคุณเอง **ห้าม commit ไฟล์ `.env` เด็ดขาด** และห้ามส่งรหัสผ่าน/Token ใน Issue, Chat หรือ Commit

## 10. วิธีใช้งาน (Run Instructions)

ติดตั้งแพ็กเกจแบบ Editable เพื่อให้เรียกคำสั่ง `vista` ได้:

```bash
pip install -e .
```

```bash
vista --version
vista --check-config configs/default.yaml
```

`--check-config` จะตรวจสอบโครงสร้าง Config อย่างเข้มงวดและแสดงค่า `config_hash` (คืน exit code `2` หากพบข้อผิดพลาด)

การเรียกใช้ Engines ใน Python (ระดับ Library):

```python
from saridpol_vista.core.engines import candle, value, structure, regime, location
from saridpol_vista.config import load_config
```

## 11. การทดสอบ (Test Instructions)

แผนการทดสอบทั้งหมดอยู่ใน `docs/test-plan.md` ปัจจุบันพัฒนาและรันแล้วคือ **T01-T06** ร่วมกับชุดทดสอบ Config Loader, Indicators, Determinism, CLI, Supply Chain Hygiene และ Regression

```bash
pytest -q
pytest -q --cov=src/saridpol_vista/core --cov-report=term-missing
```

ผล Clean-clone Test จริงเมื่อ `2026-12-12T16:17+07:00` (Windows, Python 3.11.9, Clean clone ที่ Commit `c47cd1d`):

```text
150 passed in 2.67s
all layers coverage: 91% (1853 statements, 170 missed)
```

ผลตรวจสอบบน Working Tree ล่าสุดเมื่อ `2026-12-12T19:18:28+07:00` (ที่ `05b2346` ก่อนแก้ไขเอกสาร R07): `pytest` ผ่าน **`150 passed in 0.71s`**; `vista --version` และ `vista --check-config configs/default.yaml` คืน exit code `0`

**T07-T15 ยังไม่ได้รัน (NOT RUN)** เนื่องจาก Engines 06-08, SQLite persistence และ Backtest ยังไม่ได้พัฒนา ในโครงการนี้ไม่มีการประมาณค่าผลทดสอบเด็ดขาด

ชุดทดสอบเดียวกันนี้รันบน GitHub Actions CI (`.github/workflows/ci.yml`) ทุกครั้งที่ Push ขึ้น `main` โดยผล CI จริงจะถูกบันทึกไว้ใน `CHANGELOG.md`

## 12. การวัดประสิทธิภาพ (Benchmark Instructions)

เกณฑ์ Profile และตัวชี้วัดถูกนิยามไว้ใน `docs/benchmark-plan.md`:

```bash
python benchmarks/run_profile.py --profile LOW   # PHASE 4+
```

**ยังไม่มีการรัน Benchmark จริง** ตัวเลขทรัพยากรทั้งหมดในแผนเป็นเพียงเป้าหมายการออกแบบ (Design Targets) เท่านั้น

## 13. คู่มือการพัฒนาข้ามเครื่อง (Cross-Machine Development Guide)

1. ติดตั้ง Git, Python 3.11 และ Terminal (เช่น Git Bash หรือ PowerShell บน Windows)
2. Clone repository ทางการ: `git clone https://github.com/saridpol6-cpu/SARIDPOL-VISTA.git`
3. เข้าไปในโฟลเดอร์และตรวจสถานะ: `git status`, `git log --oneline -5`
4. สร้างและเปิดใช้งาน Virtual Environment (หัวข้อ 8)
5. ติดตั้ง Dependencies: `pip install -r requirements.txt`
6. คัดลอก `.env.example` เป็น `.env` และกรอกค่าเฉพาะเครื่อง
7. เตรียมข้อมูลประวัติตามรูปแบบใน `research/README.md` (วางแผนสำหรับ PHASE 4)
8. ติดตั้งแพ็กเกจ: `pip install -e .`
9. รันชุดทดสอบ: `pytest -q`
10. เริ่มงานจาก Commit ล่าสุดเสมอ (`git pull` ก่อนเริ่ม และ Push หลังเสร็จงาน)

อ่านรายละเอียดและประวัติการทดสอบ Clean Clone เพิ่มเติมได้ใน `docs/dev-environment.md`

## 14. ข้อจำกัดที่ทราบ (Known Limitations)

- PHASE 2 พัฒนาเสร็จถึง Engine 05 เท่านั้น **ยังไม่มี Engines 06-08** จึงยังไม่สามารถสร้าง Trade Setup, คำสั่งซื้อขาย หรือการตัดสินใจด้าน Risk ได้
- `BarStore` เก็บข้อมูลในหน่วยความจำเท่านั้น ระบบจัดเก็บถาวร SQLite อยู่ในขอบเขต PHASE 3 (ออกแบบไว้ใน `docs/phase-3-sqlite-design-r06.md`)
- ค่าน้ำหนักและเกณฑ์ต่าง ๆ (`VAS`, Regime, Entry proposals) ยังเป็นข้อเสนอเบื้องต้น ต้องผ่านการทดสอบ Out-of-sample ใน PHASE 4 ก่อน
- เป้าหมายทรัพยากร (RAM ขณะว่าง <= 150 MB, ปกติ <= 350 MB, สูงสุด <= 500 MB, CPU <= 30% ของ 1 vCPU) เป็นเป้าหมายการออกแบบ ยังไม่มีผลวัดจริง
- MetaTrader 5 รองรับเฉพาะ Windows ดังนั้นการเทรดจริง (PHASE 6) จึงจำกัดบน Windows
- ขอบเขตงานวิจัยแรกมุ่งเน้นคู่ `BTCUSD` เป็นหลัก
- การทดสอบ Clean-clone portability จะทำและบันทึกใน `docs/dev-environment.md` เมื่อมีการเปลี่ยนแปลงโค้ดหรือ Supply Chain (ไม่ได้รันซ้ำกับ Commit เอกสารล้วน)
- ค่า Heikin-Ashi เป็นคุณลักษณะ (Features) เท่านั้น ห้ามใช้เป็นราคาเข้า/ปิดออเดอร์ (`tests/unit/test_engine_candle.py`)
- ยังไม่มี Real-time Spread Feed; หากไม่ส่ง `MarketContext.spread` Engine 01 จะรายงาน `spread_state = "missing"` และไม่ตีความว่าปกติ
- ตัวกรอง `EMA 200` ต้องการแท่งปิดอย่างน้อย 200 แท่ง หากไม่ถึงจะรายงาน `macro_trend = "unknown"`
- โซน Invalidation ใช้แสดงผลและประเมินความเสี่ยงเท่านั้น ระบบ Entry ต้องใช้ `entry_eligible` เท่านั้น
- ขาแม่ (`parent_leg`) ที่เก่าเกิน `location.max_leg_age_bars` (200 แท่ง) จะถูกปฏิเสธ

## 15. นโยบายความปลอดภัย (Security Notes)

- ห้าม commit ข้อมูลรับรอง (Credentials), รหัสผ่านโบรกเกอร์, API key หรือ Account ID ลงใน Code หรือ Git
- ไฟล์ `.env`, `*.db`, logs และ cache ถูกกันไว้ใน `.gitignore` แล้ว
- การเทรดด้วยเงินจริงปิดเป็นค่าเริ่มต้น (`allow_live: false`, `VISTA_ALLOW_LIVE_EXECUTION=0`) และถูกบล็อกใน Config Loader (`ConfigError`) ดูเพิ่มเติมใน `SECURITY.md` และ `docs/risk-register.md` (`R-01`)
- หากข้อมูลลับหลุดเข้า Commit ให้ถือว่ารั่วไหลทันที ต้องเพิกถอน/เปลี่ยนรหัสใหม่และแจ้งเจ้าของโครงการ การลบเฉพาะ Commit ล่าสุดไม่เพียงพอ

## 16. แผนที่เอกสาร (Documentation Map)

| เอกสาร | วัตถุประสงค์ |
|---|---|
| `ARCHITECTURE.md` | สรุปสถาปัตยกรรมและสถานะแต่ละ Layer |
| `docs/SARIDPOL_VISTA_SPEC_V1.md` | ข้อกำหนดหลักฉบับสมบูรณ์ |
| `docs/engine-interfaces.md` | สัญญา Input/Output ของ Engines |
| `docs/state-machines.md` | Lifecycle ของ Setup, Structure และ Position |
| `docs/formula-specification.md` | สูตรคำนวณและพารามิเตอร์ทั้งหมด |
| `docs/config-schema.md` | โครงสร้าง Configuration Schema |
| `docs/test-plan.md` | แผนการทดสอบ Unit, Integration และ E2E |
| `docs/benchmark-plan.md` | แผนวัดประสิทธิภาพทรัพยากร |
| `docs/license-report.md` | รายงานตรวจสอบลิขสิทธิ์และ IP |
| `sbom/saridpol-vista.cdx.json` | CycloneDX SBOM ของสภาพแวดล้อมทดสอบ |
| `sbom/dependency-licenses.json` | รายการ License จาก `pip-licenses` (Sanitize แล้ว) |
| `.github/workflows/ci.yml` | CI: รันทดสอบ Coverage และ CLI smoke tests |
| `docs/roadmap.md` | แผนพัฒนาและเกณฑ์ผ่านแต่ละเฟส |
| `docs/risk-register.md` | ทะเบียนความเสี่ยง |
| `docs/phase-3-readiness-r05.md` | R05 รายงานประเมินความพร้อม PHASE 3 (**CONDITIONAL GO**) |
| `docs/handover-r05.md` | R05 คู่มือส่งมอบงานสำหรับนักพัฒนา |
| `docs/phase-3-preimplementation-design-r06.md` | R06 เอกสารออกแบบก่อนพัฒนา PHASE 3 (**CONDITIONAL DESIGN READY**) |
| `docs/phase-3-data-contracts-r06.md` | R06 สัญญาข้อมูล `SymbolSpec`, MTF Orchestrator และ Engines 06–08 |
| `docs/phase-3-sqlite-design-r06.md` | R06 การออกแบบฐานข้อมูล SQLite, Migration, Idempotency และ Recovery |
| `docs/phase-3-test-matrix-r06.md` | R06 ตารางเคสทดสอบในอนาคต (DESIGNED — NOT RUN) |
| `docs/phase-3-decision-register-r06.md` | R06 ทะเบียนการตัดสินใจ (`DEC-01`–`DEC-15`) |
| `docs/handover-r06.md` | R06 เอกสารส่งมอบเพิ่มเติม |
| `docs/phase-3-owner-decision-brief-r07.md` | R07 สรุปประเด็นที่รอการอนุมัติจากเจ้าของโครงการ (`DEC-01`–`DEC-06`) |
| `docs/phase-3-readiness-gate-r07.md` | R07 ผลตรวจความสมบูรณ์และ Implementation Gate ก่อน PHASE 3 |
| `docs/handover-r07.md` | R07 เอกสารส่งมอบสำหรับเจ้าของโครงการและนักพัฒนา |
| `docs/delivery-acceleration-plan-r07-1.md` | R07.1 แผนเร่งการส่งมอบ (Milestones A–E สู่ MT5 EA) |
| `docs/handover-r07-1.md` | R07.1 เอกสารส่งมอบและ Implementation Increment ถัดไป |
| `README.md` | หน้าแรกของโครงการฉบับภาษาอังกฤษ (English) |

## 17. ข้อมูลอ้างอิง (Reference)

- Repository: https://github.com/saridpol6-cpu/SARIDPOL-VISTA
- เจ้าของ Repository: `saridpol6-cpu`
- เขตเวลาหลักของโครงการ: `Asia/Bangkok` (UTC+07:00)

**สร้างระบบที่เข้าใจตลาดอย่างแท้จริง ก่อนตัดสินใจเทรด**
