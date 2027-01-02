# مختصر جامع السعادات

[Open the Arabic studio](https://python-begginer1401.github.io/namaa-studio/) · [English controls](https://python-begginer1401.github.io/namaa-studio/?en)

## للمعلّمة

افتحي رابطكِ الخاص، ثم اختاري ملف الدرس أو الصقي النص. راجعي ترتيب النص إذا كان الملف بصيغة PDF. اضغطي «استمعي إلى بداية الدرس» لتجربة الصوت. عند الانتهاء اختاري «إنشاء الفيديو». انتظري حتى يظهر الدرس في «دروسي» قبل إغلاق الصفحة. يمكنكِ العودة لاحقًا ومشاهدة الفيديو أو تحميله. لا يُحفظ النص قبل الإرسال.

## Release status

The studio opens directly on the upload form. No sample or quiz is served. The editor can extract text locally. Private rendering requires an authenticated HTTPS API. The render uses Amiri and Noto Sans Arabic through Pillow with libraqm, SVG path sampling and FFmpeg H.264/AAC. The pen follows a progressive text mask, not handwritten glyph centerlines. Seven palettes share one drawing engine.

## Development and tests

The Verify workflow builds the Docker image, runs Python tests and exercises TXT and DOCX upload, language switching and horizontal overflow in Chromium. Pages deploys the allow-listed studio files from main. No production rendering runs on GitHub.

The worker prefetches up to two clips in order, reuses up to twelve recent phrases within the job, and allows sixteen speech requests per 61 seconds per worker. Frame and shaped text caches are in memory only. The browser checks active jobs every five seconds while visible.

The generic planner splits punctuation and classifies a few keywords. The authenticated API supports TXT, DOCX and text PDF imports (review extracted Arabic, no OCR), a shared family token, voice discovery and preview, status, deletion and downloads. Missing production work includes independent accounts and recovery, protected drafts, checkpointed long renders, and limits on authenticated use. No cost ceiling is enforced in code. The deployment uses the approved student subscription with spending protection enabled.

## Cloud deployment contract

The image workflow publishes tested images to GHCR. Normal pushes do not provision Azure. Validate subscription policy, available regional quota, cost, and spending approval first. The API and worker use Austria East. Storage and the existing Speech resource are in Germany West Central. Allow for cross-region traffic. Confirm the tier and current usage in Azure before calling the service. A subscription's advertised grants cannot establish that any individual operation is free.

* Use a Consumption-only Azure Container Apps environment and the public source-only GHCR package. The API uses the image default command, HTTPS ingress on port 8000 and scale to zero. Set a random FAMILY_TOKEN of at least 32 characters in the API secret store. Use only trusted devices. By default the browser remembers a verified family credential using IndexedDB and a non-exportable Web Crypto key. Anyone with access to this browser profile can open the library. Open the private link only on a trusted device. The public URL provides editing without a key entry form. Sign out to clear the local credential. This does not protect against scripts on the same origin. GitHub Pages projects share an origin, so isolate production on its own origin before handling sensitive content.
* Use a dedicated storage account with anonymous access disabled. Create a private lessons container and render queue. Inject STORAGE_CONNECTION using a secret reference, plus AZURE_SPEECH_KEY and AZURE_SPEECH_REGION for both services. Never expose those values to Pages. Use separate least-privilege credentials before a wider rollout.
* Configure an [event-driven Container Apps Job](https://learn.microsoft.com/en-us/azure/container-apps/jobs) for the render queue, with the command python server.py, one message per execution, minimum zero, maximum one, parallelism one and a timeout above the measured render time. A worker renews the message visibility every phrase. A crash allows redelivery and may repeat billable synthesis. Test duplicate delivery, timeouts, storage cleanup and cancellation before family use.
* The disabled Azure workflow targets existing named resources only. It requires authorized OIDC federation, an azure-production environment with reviewer protection, and the repository variables referenced in azure.yml. Tenant restrictions can block federation. Keep AZURE_RELEASE_APPROVED unset without approval. Only set public/config.js to an HTTPS API URL after verifying protection, billing and access. Never place credentials there.

## Cost checks

Azure CPU time, memory peaks, storage transactions and account balances remain unmeasured.

[Consumption pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/) lists monthly subscription grants of 180,000 vCPU-seconds, 360,000 GiB-seconds and two million requests. For example, a 60-second job allocated one vCPU and 2 GiB uses 60 vCPU-seconds and 120 GiB-seconds. This is an illustration, not a benchmark. Include API usage and retries. Check [Speech pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/) by tier and characters including previews, [Blob storage](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) by redundancy, retained size, transactions and transfer, plus queue polling, logging, registry and network charges. Student credits are not a free allowance.


## Operating estimate

Germany West Central [retail list](https://prices.azure.com/api/retail/prices) in USD at setup, excluding taxes and transfer

|Meter|Price|
|---|---|
|Active Consumption vCPU second|0.000024|
|Active GiB second|0.000003|
|Standard Hot LRS GB month, first tier|0.0196|
|10,000 Hot writes / reads|0.054 / 0.0043|
|10,000 queue v2 LRS operations|0.004|

One poll every ten seconds implies 259,200 polls per 30 days, or about $0.104 for a single operation per poll. Actual operations may vary. In Austria East, one hundred active 60-second executions at one CPU and 2 GiB would cost about $0.234 before grant coverage at the checked $0.000031/vCPU-second and $0.000004/GiB-second rates. Full API and worker usage, stored media and downloads vary. F0 standard neural voices have a monthly 500,000 character grant. The $1/month target is not enforced. Keep the subscription spending limit enabled. No paid registry is required for the GHCR image.

The optional bootstrap in deploy/provision.py uses azure-identity and requests. It requires explicit approval via NAMAA_DEPLOY, an absolute NAMAA_ACCESS_FILE outside the checkout for the family password and a reviewed NAMAA_IMAGE digest. Retain the access file securely and avoid running the bootstrap again to update code. It is scoped to the student subscription and creates a dedicated resource group. The optional OIDC workflow can update the existing image when an authorized tenant federation exists. It stays disabled by default.
