# نماء | Namaa Studio

[Open the Arabic lesson](https://python-begginer1401.github.io/namaa-studio/) · [English controls](https://python-begginer1401.github.io/namaa-studio/?en)

## للمعلّمة

اضغطي زر التشغيل لمشاهدة درس الإخلاص في العبادة. عند ظهور سؤال، اختاري الإجابة ثم اضغطي «متابعة». يمكنكِ إلغاء تحديد «الأسئلة» للمشاهدة المتواصلة أو اختيار «تحميل الفيديو» لحفظه. الأسئلة تعمل على الموقع فقط. الصوت تجريبي وقد يخطئ في النطق.

يمكنكِ تجربة كتابة نص في قسم «إنشاء درس». لن يُحفظ النص عند إغلاق الصفحة. إنشاء دروس جديدة وحفظها على السحابة غير متاحين حاليًا.

## Release status

The public sample includes a hand-authored storyboard and three questions. The sample is intentionally public. Never commit family material. Pages packages a fixed list of public assets only. The editor is a preview until an authenticated HTTPS API is configured. The demo uses the [MIT-licensed Emirati female Piper model](https://huggingface.co/vadimbelsky/arabic-emirati-female-piper) at the revision pinned in demo.yml. The vocalized speech input is separate from the caption text. Pronunciation needs review before teaching. The render uses Amiri and Noto Sans Arabic through Pillow with libraqm, SVG path sampling and FFmpeg H.264/AAC. The pen follows a progressive text mask, not handwritten glyph centerlines. Seven palettes share one drawing engine.

## Development and tests

The Verify workflow builds the Docker image, runs Python tests and exercises playback, a quiz pause, language switching and horizontal overflow in Chromium. Pages deploys from main. The Arabic acceptance workflow is a bounded regression test of the fixed public fixture. It accepts no production jobs. Keep the downloadable reference MP4, both subtitle files and the chapter times in studio.js in sync when replacing the fixture.

The generic planner splits punctuation and classifies a few keywords. It does not produce the custom demo storyboard for arbitrary text. The authenticated API supports TXT, DOCX and text PDF imports (review extracted Arabic, no OCR), a shared family token, voice discovery and preview, status, deletion and downloads. Missing production work includes independent accounts and recovery, protected drafts, automated question authoring, checkpointed long renders, a verified cloud rollout and limits on authenticated use. No cost ceiling is enforced in code. The private service must stay off until authorized.

## Cloud deployment contract

No cloud provisioning is performed by default. Validate subscription policy, available regional quota, cost, and spending approval first. The existing Speech region is germanywestcentral. Confirm the tier and current usage in Azure before calling the service. A subscription's advertised grants cannot establish that any individual operation is free.

* Use an existing Azure Container Apps environment and private registry with pull access for both services. The API uses the image default command, HTTPS ingress on port 8000 and scale to zero. Set a random FAMILY_TOKEN of at least 32 characters in the API secret store. Use only trusted devices. The demo keeps the token in memory. GitHub Pages projects share an origin, so isolate production on its own origin before handling sensitive content.
* Use a dedicated storage account with anonymous access disabled. Create a private lessons container and render queue. Inject STORAGE_CONNECTION using a secret reference, plus AZURE_SPEECH_KEY and AZURE_SPEECH_REGION for both services. Never expose those values to Pages. Use separate least-privilege credentials before a wider rollout.
* Configure an [event-driven Container Apps Job](https://learn.microsoft.com/en-us/azure/container-apps/jobs) for the render queue, with the command python server.py, one message per execution, minimum zero, maximum one, parallelism one and a timeout above the measured render time. A worker renews the message visibility every phrase. A crash allows redelivery and may repeat billable synthesis. Test duplicate delivery, timeouts, storage cleanup and cancellation before family use.
* The disabled Azure workflow targets existing named resources only. It requires authorized OIDC federation, an azure-production environment with reviewer protection, and the repository variables referenced in azure.yml. Tenant restrictions can block federation. Keep AZURE_RELEASE_APPROVED unset without approval. Only set public/config.js to an HTTPS API URL after verifying protection, billing and access. Never place credentials there.

## Cost checks

The demo MP4 occupies 946,992 bytes. The 41.62-second sample used GitHub-hosted test infrastructure and no Azure calls. Azure CPU time, memory peaks, storage transactions and account balances remain unmeasured.

[Consumption pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/) lists monthly subscription grants of 180,000 vCPU-seconds, 360,000 GiB-seconds and two million requests. For example, a 60-second job allocated one vCPU and 2 GiB uses 60 vCPU-seconds and 120 GiB-seconds. This is an illustration, not a benchmark. Include API usage and retries. Check [Speech pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/) by tier and characters including previews, [Blob storage](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) by redundancy, retained size, transactions and transfer, plus queue polling, logging, registry and network charges. Student credits are not a free allowance.
