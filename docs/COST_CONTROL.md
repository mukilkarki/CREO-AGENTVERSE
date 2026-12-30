# Cost control (target ₹0)

Checked 30 December 2026. Free tiers change; recheck before relying on them.

| Service | Free allowance | Card | When exhausted | Alternative |
|---|---|---|---|---|
| Render web service | 750 instance hours/month per workspace; sleeps after 15 min idle | Not stated on docs page | Free services suspended until next month | Other container hosts (check terms) |
| Neon Postgres | 1 GB per project, 100 CU-hours/month, 5 GB transfer | Not stated as required | Compute suspended, or writes fail when storage is full | Supabase |
| Vercel Hobby | 100 GB transfer, 1M function invocations | Not stated on pages checked | Feature paused, typically for 30 days | Cloudflare, Netlify |
| Gemini API | Free tier with per-model quotas, shown in Google AI Studio (not verified here) | Check at signup | Requests fail with HTTP 429; the app shows it | Groq, OpenRouter, remote Ollama |
| Groq / OpenRouter | Free quotas (not verified here) | Check at signup | Same | Each other, Gemini |

Notes
- Do not use Render's free Postgres: it expires 30 days after creation.
- Vercel has restricted Hobby to non-commercial use in its terms. Check this before using it for Creovisia business.
- Free model tiers may use your prompts to improve their products. Read the terms before sending private data.

Sources: https://render.com/docs/free · https://neon.com/docs/introduction/plans ·
https://vercel.com/docs/plans/hobby
