# 내 노트북에서 돌릴 수 있는 상용 가능 무료 모델 — Hugging Face

> **확인일: 2026-12-14**. 라이선스·크기·다운로드 수는 Hugging Face 공식 API(`/api/models/<id>`)와 각 모델 카드·LICENSE 파일에서 직접 확인했다.
> 라이선스는 바뀔 수 있으니 **실제로 서비스에 넣기 전에 모델 페이지의 LICENSE를 다시 확인**한다. 이 문서는 법률 자문이 아니다.

---

## 1. 내 노트북 사양 진단

| 항목 | 값 | AI 모델 관점에서의 의미 |
|---|---|---|
| 기종 | LG gram 15 (15ZD90Q-GX56K, 2022) | 얇고 가벼운 사무용 노트북 |
| CPU | Intel Core i5-1240P — 12코어(P코어 4 + E코어 8) / 16스레드 | 모델은 **CPU로 추론**한다 |
| RAM | 16 GB LPDDR5-5200 (온보드, 증설 불가) | Windows·VS Code·브라우저가 5~7 GB를 쓰므로 **모델에 쓸 수 있는 건 약 8~10 GB** |
| GPU | Intel Iris Xe 내장 그래픽 (RAM 공유) | **NVIDIA GPU 없음 → CUDA 불가**. PyTorch GPU 가속, vLLM, 대부분의 학습(파인튜닝)은 사실상 불가 |
| 저장공간 | C: 291 GB 남음 | 모델 파일 저장은 충분 |
| OS | Windows 11 Pro | Ollama · LM Studio · llama.cpp 모두 지원 |

### 결론 — 이 노트북의 현실적인 범위

| 등급 | 기준(4비트 양자화 GGUF 기준 메모리) | 대략 속도(추정) | 표시 |
|---|---|---|---|
| 쾌적 | 모델 메모리 **3 GB 이하** (≈ 4B 파라미터 이하) | 초당 10~25 토큰 | ✅ |
| 가능하지만 느림 | **3~7 GB** (≈ 7~12B) | 초당 3~7 토큰 | 🟡 |
| 사실상 어려움 | **7 GB 초과** (≈ 14B 이상, 대형 MoE) | 메모리 부족·디스크 스왑 | 🔴 |

- 메모리 추정식: **4비트(Q4_K_M) ≈ 파라미터(B) × 0.6 GB + 0.5 GB**. 원본(BF16)으로 올리면 **× 2 GB**라서 3B 모델도 6 GB가 넘는다 → LLM은 **양자화된 GGUF**로 돌린다.
- 임베딩·음성인식·시계열처럼 **1B 이하 모델은 원본 그대로 `transformers`/`sentence-transformers`로 CPU에서 충분히** 돈다.
- 속도는 메모리 대역폭(약 70 GB/s)으로 계산한 **추정치**다. 실제로 재 보려면 `ollama run <모델> --verbose`의 `eval rate`를 본다.

---

## 2. 라이선스 먼저 — 무엇이 "무료 + 상용 가능"인가

| 구분 | 라이선스 | 상용 | 지킬 것 |
|---|---|---|---|
| 🟢 **완전 자유** | **Apache-2.0**, **MIT** | 가능 | 라이선스 전문·저작권 고지 포함. Apache는 수정 사실 표시 + 특허 조항 |
| 🟡 **조건부** | 회사별 자체 라이선스 (kanana, LFM, Llama, Gemma(구버전), HAI-DEF 등) | 조건 안에서 가능 | 매출·사용자 수 상한, 표기 의무, 재판매 금지 등 — 아래 4장 |
| 🔴 **상용 불가** | `*-NC`, `non-commercial`, `qwen-research` 등 | 불가 | 연구·학습용만 |
| ⚠️ **카피레프트** | AGPL-3.0 (예: YOLO11) | 가능하나 | **서비스 전체 소스 공개 의무** → 사실상 유료 라이선스 필요 |

> 이 문서의 3장은 전부 🟢(Apache-2.0 또는 MIT)이다. "모델 가중치"의 라이선스이며, 모델이 만든 결과물의 정확성·저작권·개인정보 책임은 사용자에게 있다. **의료 분야에서 진단 보조로 쓰면 별도로 의료기기 인허가 대상이 될 수 있다.**

---

## 3. 🟢 상용 가능 모델 목록 (Apache-2.0 / MIT)

표의 열: **크기** = 전체 파라미터(HF API 기준) · **4bit 메모리** = 위 추정식 · **노트북** = 1장 등급 · **다운로드** = 최근 30일(HF API).

### 3-1. 대화·글쓰기 LLM (텍스트 생성)

| 모델 | 제작 | 크기 | 라이선스 | 한국어 | 문맥 길이 | 4bit 메모리 | 노트북 | 다운로드 |
|---|---|---|---|---|---|---|---|---|
| [Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) | Alibaba | 0.87B | Apache-2.0 | ✅ | 262K | ~1 GB | ✅ | 179만 |
| [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | Alibaba | 2.27B | Apache-2.0 | ✅ | 262K | ~1.9 GB | ✅ | 312만 |
| [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | Alibaba | 4.66B | Apache-2.0 | ✅ | 262K | ~3.3 GB | ✅ | 348만 |
| [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | Alibaba | 9.65B | Apache-2.0 | ✅ | 262K | ~6.3 GB | 🟡 | 445만 |
| [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | Alibaba | 4.02B | Apache-2.0 | ✅ | 262K | ~2.9 GB | ✅ | 1,690만 |
| [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | Alibaba | 2.03B | Apache-2.0 | ✅ | 32K | ~1.7 GB | ✅ | 191만 |
| [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it) | Google | 5.12B (실효 2B) | Apache-2.0 | ✅ | 128K | ~3 GB | ✅ | 260만 |
| [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it) | Google | 8.0B (실효 4B) | Apache-2.0 | ✅ | 128K | ~5 GB | 🟡 | 354만 |
| [google/gemma-4-12B-it](https://huggingface.co/google/gemma-4-12B-it) | Google | 11.96B | Apache-2.0 | ✅ | 256K | ~7.7 GB | 🟡~🔴 | 138만 |
| [microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct) | Microsoft | 3.84B | MIT | 🟡 | 128K | ~2.8 GB | ✅ | 28만 |
| [microsoft/Phi-4-mini-reasoning](https://huggingface.co/microsoft/Phi-4-mini-reasoning) | Microsoft | 3.84B | MIT | ❌ (영어) | 128K | ~2.8 GB | ✅ | 10만 |
| [mistralai/Ministral-3-3B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512) | Mistral AI | 3.85B | Apache-2.0 | ✅ | 256K | ~2.8 GB | ✅ | 8.8만 |
| [mistralai/Ministral-3-8B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512) | Mistral AI | 8.92B | Apache-2.0 | ✅ | 256K | ~5.9 GB | 🟡 | 6.1만 |
| [ibm-granite/granite-4.1-3b](https://huggingface.co/ibm-granite/granite-4.1-3b) | IBM | 3.4B | Apache-2.0 | ✅ | 128K | ~2.5 GB | ✅ | 10만 |
| [ibm-granite/granite-4.1-8b](https://huggingface.co/ibm-granite/granite-4.1-8b) | IBM | 8.79B | Apache-2.0 | ✅ | 128K | ~5.8 GB | 🟡 | 1.9만 |
| [ibm-granite/granite-4.0-h-tiny](https://huggingface.co/ibm-granite/granite-4.0-h-tiny) | IBM | 6.94B (MoE) | Apache-2.0 | ✅ | 128K | ~4.7 GB | 🟡 (MoE라 빠른 편) | 5.1만 |
| [HuggingFaceTB/SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) | Hugging Face | 3.08B | Apache-2.0 | ❌ | 64K (YaRN 128K) | ~2.3 GB | ✅ | 16만 |
| [kakaocorp/kanana-1.5-2.1b-instruct-2505](https://huggingface.co/kakaocorp/kanana-1.5-2.1b-instruct-2505) | 카카오 | 2.32B | Apache-2.0 | ✅✅ 특화 | 32K | ~1.9 GB | ✅ | 0.5만 |
| [kakaocorp/kanana-1.5-8b-instruct-2505](https://huggingface.co/kakaocorp/kanana-1.5-8b-instruct-2505) | 카카오 | 8.03B | Apache-2.0 | ✅✅ 특화 | 32K | ~5.3 GB | 🟡 | 0.8만 |
| [allenai/Olmo-3-7B-Instruct](https://huggingface.co/allenai/Olmo-3-7B-Instruct) | AI2 | 7.3B | Apache-2.0 | ❌ | - | ~4.9 GB | 🟡 | 10만 |
| [deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B](https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B) | DeepSeek | 1.78B | MIT | 🟡 | - | ~1.6 GB | ✅ | 49만 |

**모델별 상세 요약**

| 모델 | 한 줄 요약 | 강점 | 약점·주의 | 추천 용도 |
|---|---|---|---|---|
| Qwen3.5 (0.8B/2B/4B/9B) | 2026년 2월 공개, **텍스트+이미지를 함께 학습**한 통합 모델. 201개 언어 | 같은 크기에서 최상위권 성능, 이미지 이해 기본 탑재, 긴 문맥 | 생각(thinking) 모드가 길어지면 CPU에서 느림 → 끄고 쓰기 | **이 노트북의 1순위 범용 모델**(4B). 0.8B는 분류·추출용 |
| Qwen3-4B-Instruct-2507 | 텍스트 전용 4B, 생각 모드 없는 즉답형 | 다운로드 1위급, 자료·예제가 가장 많음 | 이미지 불가 | 빠른 대화·요약·JSON 추출 |
| Qwen3-1.7B | 작은 텍스트 모델, 생각 모드 켜고 끄기 가능 | 가볍고 빠름 | 지식량 적음 | 실습용·간단한 분류 |
| Gemma 4 E2B / E4B | Google, **Gemma 4부터 Apache-2.0으로 변경**. 텍스트·이미지·**오디오** 입력, 노트북·휴대폰용 설계 | PLE 구조로 실제 메모리 사용이 전체 파라미터보다 작음, 35개+ 언어 바로 지원(사전학습 140개+), 함수 호출 | 전체 파라미터가 커서 원본(BF16) 로드는 무거움 → QAT GGUF 사용 | 음성+텍스트를 한 모델로, 온디바이스 데모 |
| Gemma 4 12B | 인코더 없이 이미지·오디오를 바로 받는 "Unified" 12B | 성능 높음 | 이 노트북에선 한계치(창을 다 닫아야 함) | 꼭 필요할 때만 |
| Phi-4-mini-instruct | Microsoft 3.8B, 추론·수학 강함 | MIT 라이선스(가장 단순), 128K | 한국어는 보통 수준 | 영어 자료 요약, 코드 보조 |
| Phi-4-mini-reasoning | 수학 추론 특화 | 단계별 풀이 | 영어 중심, 일반 대화 약함 | 수학·논리 문제 |
| Ministral 3 (3B/8B) | Mistral의 엣지용 모델, **이미지 입력 지원**, 256K | 시스템 프롬프트 준수 좋음, 번역 | 온도 0.1 미만 권장(카드 안내) | 실시간 번역, 문서 질의 |
| Granite 4.1 (3B/8B) | IBM 기업용, 한국어 포함 12개 언어 공식 지원 | **학습 데이터가 허용 라이선스 위주로 공개** → 기업 감사·컴플라이언스에 유리 | 창의적 글쓰기는 평범 | 사내 문서 RAG, 도구 호출 에이전트 |
| Granite 4.0 H-Tiny | Mamba-트랜스포머 혼합 MoE (활성 약 1B) | 긴 문맥에서도 메모리 적게 씀, 같은 크기 대비 빠름 | llama.cpp 등 최신 버전 필요 | 긴 문서 처리 |
| SmolLM3-3B | Hugging Face, **학습 과정·데이터 전부 공개** | 완전 공개(재현 가능), 교육용 최고 | 한국어 미지원(6개 유럽어) | LLM 원리 학습, 영어 작업 |
| kanana-1.5 (2.1B/8B) | 카카오, **한국어 특화** + Apache-2.0 | 한국어 자연스러움 최상위, 상용 조건 없음 | 1.5세대(2025.5) — 신형 kanana-2는 라이선스가 다름(4장) | **한국어 서비스의 1순위** |
| Olmo 3 7B | AI2, 데이터·코드·체크포인트 완전 공개 | 연구 투명성 | 영어 중심 | 연구·재현 실험 |
| DeepSeek-R1-Distill-Qwen-1.5B | R1 추론을 1.5B에 증류 | 작은데 수학 추론 가능 | 한국어 약함, 생각이 매우 김 | 추론 과정 관찰 실습 |

### 3-2. 임베딩·리랭커 (검색·RAG·유사도)

| 모델 | 제작 | 크기 | 라이선스 | 한국어 | 벡터 차원 | 노트북 | 다운로드 | 요약·추천 |
|---|---|---|---|---|---|---|---|---|
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | BAAI | 0.57B | MIT | ✅ | 1024 | ✅ | 3,626만 | 다국어 RAG의 **사실상 표준**. dense+sparse+multi-vector 동시 지원, 8K 문맥 |
| [dragonkue/BGE-m3-ko](https://huggingface.co/dragonkue/BGE-m3-ko) | 개인(dragonkue) | 0.57B | Apache-2.0 | ✅✅ | 1024 | ✅ | 20만 | bge-m3를 **한국어로 추가 학습** — 한국어 검색 정확도 ↑ |
| [nlpai-lab/KURE-v1](https://huggingface.co/nlpai-lab/KURE-v1) | 고려대 NLP&AI | 0.57B | MIT | ✅✅ | 1024 | ✅ | 52만 | 한국어 검색 특화 임베딩, 한국어 벤치마크 상위권 |
| [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | Microsoft | 0.12B | MIT | ✅ | 384 | ✅ | 1,070만 | **가장 가볍고 빠름** — 대량 문서 빠른 색인 |
| [intfloat/multilingual-e5-large-instruct](https://huggingface.co/intfloat/multilingual-e5-large-instruct) | Microsoft | 0.56B | MIT | ✅ | 1024 | ✅ | 193만 | 지시문(instruction)으로 작업별 최적화 |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Alibaba | 0.6B | Apache-2.0 | ✅ | 최대 1024 | ✅ | 484만 | 다국어 성능 상위, 차원 줄이기(MRL) 지원 |
| [google/embeddinggemma-2](https://huggingface.co/google/embeddinggemma-2) | Google | 0.74B | Apache-2.0 | ✅ | 768 (128~768) | ✅ | 29만 | **텍스트·이미지·영상·음성**을 한 벡터 공간에, 필요한 인코더만 로드(텍스트만 270M) |
| [ibm-granite/granite-embedding-278m-multilingual](https://huggingface.co/ibm-granite/granite-embedding-278m-multilingual) | IBM | 0.28B | Apache-2.0 | ✅ | 768 | ✅ | 29만 | 기업용, 학습 데이터 출처 관리 |
| [mistralai/Mistral-Multimodal-Embed-1B](https://huggingface.co/mistralai/Mistral-Multimodal-Embed-1B) | Mistral AI | 1.24B | Apache-2.0 | ✅ | 1024 | ✅ | 1.9만 | 2026.11 공개, **이미지·영상↔다국어 텍스트** 검색(CLIP 계열) |
| [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | SBERT | 0.02B | Apache-2.0 | ❌ | 384 | ✅ | 1.48억 | 입문 예제의 단골, 영어 전용 |
| [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | BAAI | 0.57B | Apache-2.0 | ✅ | (리랭커) | ✅ | 1,309만 | 검색 결과 순위 재정렬 — RAG 정확도 크게 개선 |
| [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | Alibaba | 0.6B | Apache-2.0 | ✅ | (리랭커) | ✅ | 114만 | Qwen3 임베딩과 짝 |

### 3-3. 음성 — 받아쓰기(STT)·음성 합성(TTS)

| 모델 | 제작 | 크기 | 라이선스 | 한국어 | 노트북 | 다운로드 | 요약·추천 |
|---|---|---|---|---|---|---|---|
| [openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | OpenAI | 0.81B | MIT | ✅ | ✅ (느린 편) | 441만 | 99개 언어 받아쓰기, large-v3를 빠르게 줄인 버전. **한국어 STT 1순위** |
| [openai/whisper-small](https://huggingface.co/openai/whisper-small) | OpenAI | 0.24B | Apache-2.0 | ✅ | ✅ | 508만 | CPU에서 빠름, 정확도는 turbo보다 낮음 |
| [Qwen/Qwen3-ASR-0.6B](https://huggingface.co/Qwen/Qwen3-ASR-0.6B) | Alibaba | 0.94B | Apache-2.0 | ✅ | ✅ | 25만 | 30개 언어 + 언어 자동 판별, 시끄러운 환경에 강함 |
| [Qwen/Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B) | Alibaba | 2.35B | Apache-2.0 | ✅ | 🟡 | 205만 | 정확도 우선 버전 |
| [ibm-granite/granite-speech-5.0-470m-turboctc](https://huggingface.co/ibm-granite/granite-speech-5.0-470m-turboctc) | IBM | 0.47B | Apache-2.0 | ❌ | ✅ | 4.1만 | 매우 빠른 CTC 방식, 7개 언어(영·불·독·서·포·이·일) — **한국어 없음** |
| [Qwen/Qwen3-TTS-12Hz-0.6B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base) | Alibaba | 0.91B | Apache-2.0 | ✅ | ✅ | 103만 | 10개 언어 음성 합성, **3초 음성으로 목소리 복제**, 지연 97ms. ⚠️ 목소리 복제는 본인 동의 필수 |
| [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | hexgrad | 0.08B | Apache-2.0 | ❌ | ✅ | 1,403만 | 초경량 TTS, 영어 위주 |

### 3-4. 이미지 이해·문서(OCR)

| 모델 | 제작 | 크기 | 라이선스 | 한국어 | 노트북 | 다운로드 | 요약·추천 |
|---|---|---|---|---|---|---|---|
| [Qwen/Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) | Alibaba | 2.13B | Apache-2.0 | ✅ | ✅ | 95만 | 이미지 설명·표 읽기·OCR. (Qwen3.5도 이미지 가능) |
| [Qwen/Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) | Alibaba | 4.44B | Apache-2.0 | ✅ | ✅ | 119만 | 2B보다 정확 |
| [ibm-granite/granite-docling-v2-500m](https://huggingface.co/ibm-granite/granite-docling-v2-500m) | IBM | 0.58B | Apache-2.0 | ✅ | ✅ | 1.9만 | **PDF·스캔 문서 → 구조화 마크업**(표·수식·읽는 순서 보존). 한·중·일 크게 개선. 보고서 PDF 데이터화에 최적 |
| [ibm-granite/granite-vision-5.0-4b](https://huggingface.co/ibm-granite/granite-vision-5.0-4b) | IBM | 4.0B | Apache-2.0 | 🟡 | ✅~🟡 | 0.3만 | **차트 → CSV 추출**, 표·문서 이해 특화 |
| [HuggingFaceTB/SmolVLM2-2.2B-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct) | Hugging Face | 2.25B | Apache-2.0 | ❌ | ✅ | 19만 | 이미지·짧은 영상 이해, 영어 |
| [microsoft/Florence-2-base](https://huggingface.co/microsoft/Florence-2-base) | Microsoft | 0.23B | MIT | ❌ | ✅ | 1,537만 | 캡션·객체 탐지·OCR을 한 모델로, 매우 가벼움 |

### 3-5. 시계열 예측 (대기질·환자 수 같은 시간 데이터)

| 모델 | 제작 | 크기 | 라이선스 | 노트북 | 다운로드 | 요약·추천 |
|---|---|---|---|---|---|---|
| [amazon/chronos-2](https://huggingface.co/amazon/chronos-2) | Amazon | 0.12B | Apache-2.0 | ✅ | 1,182만 | **학습 없이(zero-shot) 바로 예측**, 다변량·공변량(예: 기온) 지원, CPU 가능. `scripts/air_snapshot.sh`로 모으는 대기질 시계열 예측에 바로 쓸 수 있다 |
| [amazon/chronos-bolt-small](https://huggingface.co/amazon/chronos-bolt-small) | Amazon | 0.05B | Apache-2.0 | ✅ | 110만 | 더 작고 빠른 단변량 예측 |
| [ibm-granite/granite-timeseries-ttm-r2](https://huggingface.co/ibm-granite/granite-timeseries-ttm-r2) | IBM | 수백만 | Apache-2.0 | ✅ | 9만 | 초소형(1M대) 예측 모델, 파인튜닝도 CPU로 가능 |

### 3-6. 의료·개인정보·이미지 기타

| 모델 | 제작 | 크기 | 라이선스 | 노트북 | 요약·추천 |
|---|---|---|---|---|---|
| [openai/privacy-filter](https://huggingface.co/openai/privacy-filter) | OpenAI | 1.4B (활성 50M) | Apache-2.0 | ✅ | 텍스트에서 **개인정보(PII) 찾아 가리기**, 8개 범주, 128K 문맥. ⚠️ 영어 중심 — 한국어 이름·주민번호 등은 성능이 떨어질 수 있어 정규식과 함께 쓸 것 |
| [microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224) | Microsoft | ~0.2B | MIT | ✅ | 의학 논문 그림 1,500만 쌍으로 학습한 의료 이미지-텍스트 모델. 의료 영상 zero-shot 분류(연구용 성능) |
| [PekingU/rtdetr_v2_r18vd](https://huggingface.co/PekingU/rtdetr_v2_r18vd) | 북경대 | 0.02B | Apache-2.0 | ✅ | 실시간 객체 탐지 — **YOLO(AGPL)의 상용 대안** |
| [facebook/detr-resnet-50](https://huggingface.co/facebook/detr-resnet-50) | Meta | 0.04B | Apache-2.0 | ✅ | 고전 객체 탐지, 예제 많음 |
| [black-forest-labs/FLUX.1-schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) | Black Forest Labs | 11.89B | Apache-2.0 | 🔴 | 고품질 이미지 생성(4단계). 동의 버튼(gated) 필요. **이 노트북에선 한 장에 수 분 이상** |

### 3-7. 🟢 이지만 이 노트북에서는 무리인 최신 모델 (참고)

| 모델 | 크기 | 라이선스 | 이유 |
|---|---|---|---|
| [openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b) | 20.9B (활성 3.6B) | Apache-2.0 | 4bit도 약 13 GB → RAM 16 GB에서 다른 프로그램과 함께 못 돌림 |
| [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | 25.8B | Apache-2.0 | 약 16 GB |
| [mistralai/Ministral-3-14B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512) | 13.95B | Apache-2.0 | 약 9 GB — 한계 초과 |
| [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | 35B급 MoE (2026.12.3 공개) | Apache-2.0 | 20 GB 이상 |
| [allenai/Molmo3-8B](https://huggingface.co/allenai/Molmo3-8B) | 8.7B | Apache-2.0 | 🟡 — 이미지 처리까지 하면 매우 느림 |

---

## 4. 🟡 조건부 상용 — 쓰기 전에 조건 확인

| 모델 | 라이선스 | 상용 조건 (LICENSE 원문에서 확인) |
|---|---|---|
| [kakaocorp/kanana-2-3b-instruct](https://huggingface.co/kakaocorp/kanana-2-3b-instruct), [kanana-2-1.3b-instruct](https://huggingface.co/kakaocorp/kanana-2-1.3b-instruct), [kanana-2-1.3b-embedding](https://huggingface.co/kakaocorp/kanana-2-1.3b-embedding) | Kanana Open License | **내 서비스 개발·운영은 무료로 가능**(4.2조). 단, ① API·클라우드로 남에게 판매 ② SI·온프레미스 납품 ③ 온디바이스 탑재 판매는 **카카오 별도 계약**(4.1조). **"Powered by Kanana" 표시 의무**, 파생 모델 이름 앞에 "Kanana" 붙이기(3.1조) |
| [LiquidAI/LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B), LFM2 시리즈 | LFM Open License 1.0 | **연 매출 1,000만 달러 미만 회사만** 상용 가능(5조) |
| [mistralai/Timestral-28M](https://huggingface.co/mistralai/Timestral-28M) 등 Timestral | Modified MIT | **월 매출 2,000만 달러 초과 회사는 사용 불가**. 저작권 고지 필수 |
| [naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B](https://huggingface.co/naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B) | HyperCLOVA X SEED License | 동의(gated) 후에만 원문 열람 가능 — **이번에 원문을 확인하지 못함**. 로그인·동의 후 직접 확인할 것 |
| [meta-llama/Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | Llama 3.2 Community License | 월간 활성 사용자 7억 명 초과 시 별도 계약, "Built with Llama" 표기, 이용 정책 준수. 동의(gated) 필요 |
| [google/embeddinggemma-300m](https://huggingface.co/google/embeddinggemma-300m) | Gemma Terms of Use (구 라이선스) | 사용 금지 정책 준수 조건. **후속작 embeddinggemma-2는 Apache-2.0이므로 그쪽 권장** |
| [google/medgemma-2-E4B-it](https://huggingface.co/google/medgemma-2-E4B-it) | Health AI Developer Foundations | 의료용 개발 기반 모델. 임상 사용 전 검증 책임, 이용 약관 동의(gated) 필요 |
| [stabilityai/sd-turbo](https://huggingface.co/stabilityai/sd-turbo) | Stability AI Community License | 모델 카드: "상용은 stability.ai/license 참조" — 매출 기준 조건이 있으므로 원문 확인 |

## 5. 🔴 상용 불가 / ⚠️ 주의 (헷갈리기 쉬운 것)

| 모델 | 라이선스 | 이유 |
|---|---|---|
| [LGAI-EXAONE/EXAONE-4.0-1.2B](https://huggingface.co/LGAI-EXAONE/EXAONE-4.0-1.2B) | EXAONE AI Model License 1.2 **- NC** | 비상업용(NC). 한국어 성능은 좋지만 상용 불가 |
| [google/timesfm-3.0-pytorch](https://huggingface.co/google/timesfm-3.0-pytorch) | TimesFM Non-Commercial License | 비상업용 → 시계열은 **chronos-2**(Apache) 사용 |
| [Qwen/Qwen-Image-2.1-Turbo](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo) | Qwen Research License | 연구용. **Qwen이라고 다 Apache가 아님** — 모델마다 확인 |
| [Ultralytics/YOLO11](https://huggingface.co/Ultralytics/YOLO11) | AGPL-3.0 | 상용은 가능하지만 **서비스 전체 소스 공개 의무** → 비공개 서비스면 유료 라이선스 필요. 대안: RT-DETR(Apache) |

---

## 6. 이 노트북 추천 조합 (헬스케어 데이터 분석 기준)

| 하고 싶은 일 | 추천 모델 (모두 🟢) | 메모리 |
|---|---|---|
| 한국어 대화·요약·보고서 초안 | **kanana-1.5-2.1b-instruct** 또는 **Qwen3.5-4B** | 2~3.3 GB |
| 표·글에서 JSON 뽑기 | Qwen3-4B-Instruct-2507 (생각 모드 없음) | 2.9 GB |
| 한국어 문서 검색(RAG) | **BGE-m3-ko**(또는 KURE-v1) + **bge-reranker-v2-m3** | 각 ~1.2 GB(원본) |
| PDF·스캔 보고서 → 데이터 | granite-docling-v2-500m | ~1.2 GB(원본) |
| 대기질·환자 수 예측 | **chronos-2** | ~0.5 GB |
| 회의·인터뷰 받아쓰기 | whisper-large-v3-turbo (빠르게: whisper-small) | ~1.6 GB(원본) |
| 개인정보 가리기 | privacy-filter + 한국어 정규식 | ~3 GB(원본) |

### 실행 도구

| 도구 | 용도 | 설치 |
|---|---|---|
| **Ollama** | LLM을 명령 한 줄로 실행 (`ollama run qwen3.5:4b`) | `winget install Ollama.Ollama` |
| **LM Studio** | 화면에서 GGUF 모델 검색·다운로드·대화 | lmstudio.ai |
| `sentence-transformers` | 임베딩·리랭커 | `uv add sentence-transformers` |
| `transformers` | Whisper, docling, privacy-filter 등 | `uv add transformers torch` (CPU판) |
| `chronos-forecasting` | chronos-2 | `uv add chronos-forecasting` |

> Ollama·LM Studio에서 쓰는 모델 이름은 Hugging Face 이름과 다르다(예: Qwen3.5는 Ollama에서 `qwen3.5:0.8b` · `2b` · `4b` · `9b`). 다른 모델의 정확한 태그는 각 도구의 모델 검색에서 확인한다.

---

## 7. 이 목록을 다시 확인하는 방법

```bash
# 모델 하나의 라이선스·크기·동의 필요 여부 확인
curl -s https://huggingface.co/api/models/Qwen/Qwen3.5-4B \
  | jq '{id, license: .cardData.license, license_name: .cardData.license_name, gated, params_B: ((.safetensors.total // 0)/1e9), downloads}'

# Apache-2.0 텍스트 생성 모델을 다운로드 순으로 20개
curl -s "https://huggingface.co/api/models?filter=license:apache-2.0&pipeline_tag=text-generation&sort=downloads&direction=-1&limit=20" \
  | jq -r '.[] | "\(.downloads)\t\(.id)"'
```

- `license: other`이면 **반드시 `license_name`과 LICENSE 파일을 열어 본다** (kanana-2, LFM, Timestral이 모두 `other`).
- `gated`가 `auto`/`manual`이면 Hugging Face 로그인 후 약관 동의가 필요하다.
