**Grammar notes**

1. **"real production project"** → **"a real production project"**. Singular countable nouns need an article. Spanish often drops it here ("dame proyecto real" is already wrong in Spanish too, but "dame un proyecto" maps directly to "give me a project").
2. **"that I have develop"** → **"that I can develop"**. Two problems: after *have*, the verb must be a past participle (*developed*), but the real issue is meaning. You are describing a project you want to build in the future, not one already finished, so the correct modal is *can* or *could*.
3. **Comma splice.** "...develop, give me the entire idea..." joins two complete sentences with a comma. Use a period, or join them with *and*.
4. **Repetition.** *Develop* appears twice. Swap the second one for *build* so the sentence does not echo itself.

**Clean version:** "Give me a real production project that I can develop. Give me the complete idea so I can build it."

---

# Claim Denial Intelligence (CDI)

An AI system that reads denied medical claims, explains why they were denied, finds the payer policy that governs the decision, and drafts an appeal letter with real citations. It then ranks the whole denial queue by expected dollar recovery.

## Why this project and not another one

Every AI engineering applicant this year is submitting a chatbot over a PDF. You have something none of them have: three years inside healthcare billing at Experian Health. You know CARC and RARC codes, 835 remittance files, CPT modifiers, and effective dating rules. That domain knowledge is the moat, and it makes the project credible in an interview in a way a generic RAG demo never will be.

The business case is real: roughly one in ten claims gets denied, most denials are never reworked because staff time costs more than the claim is worth, and a large share of the ones that *are* appealed get overturned. An automated triage and drafting layer is money left on the floor. Hiring managers understand this instantly.

## Hard rule before you write a line

Use zero Experian data, zero Experian code, and zero real PHI. Everything here is buildable from public sources. Say this explicitly in your README, because a reviewer will wonder, and answering the question before it is asked reads as maturity.

## Data sources, all public and free

- **CARC and RARC code lists**: the standard claim adjustment and remark code sets, published openly.
- **Medicare Coverage Database**: LCDs and NCDs, thousands of real coverage policies as PDFs and HTML.
- **CMS Internet-Only Manuals**: the billing rules themselves.
- **Synthea**: an open synthetic patient generator that produces realistic claims with no real people in them.
- **Sample 835 files**: Medicare publishes test remittance files for exactly this purpose.

That gives you a real corpus, real codes, and fake patients. Production shaped, zero risk.

## Architecture

**1. Ingestion.** Parse 835 remittance files (or a denial CSV) into normalized claim records: claim ID, CPT/HCPCS, ICD-10, modifiers, dates of service, billed amount, allowed amount, payer, CARC/RARC codes. This is the piece your MuleSoft background makes trivial, so do not overspend time on it.

**2. PHI scrubbing gate.** Every record passes through a redaction layer before any text reaches the model: names, MRNs, dates of birth, addresses. Use Microsoft Presidio plus your own validators. Fail closed: if redaction confidence is low, the record does not go to the LLM. This is your Experian de-identification story turned into code.

**3. Denial classifier.** Structured output call returning a validated Pydantic object: category (eligibility, coding error, medical necessity, timely filing, duplicate, prior auth, coordination of benefits, bundling), root cause in plain language, appealability score, confidence. Retries on parse failure.

**4. Retrieval layer.** pgvector on Supabase over the policy corpus, chunked with section headers preserved so citations point somewhere real. Hybrid search: keyword match on the exact CPT and CARC codes, vector search on the narrative. Pure vector search fails badly on code lookups, and knowing that is itself an interview answer.

**5. Agent.** LangGraph with five tools: `search_policy`, `lookup_claim_history` (mock API), `validate_code_pair` (CPT/ICD compatibility, modifier rules), `draft_appeal`, `escalate_to_human`. Conditional routing: if confidence falls below threshold, or the billed amount exceeds a cutoff, or the category is medical necessity, the graph routes to a human review node instead of drafting automatically.

**6. Output.** An appeal letter draft that quotes the governing policy section with a citation, plus a work queue sorted by expected recovery, calculated as overturn probability times allowed amount. The ranking is what turns a demo into a product: it tells a billing team which twelve of their four hundred denials to work today.

**7. Serving.** FastAPI with a streaming single-claim endpoint and an async batch endpoint that processes a whole file concurrently with a semaphore cap. Docker, deployed somewhere with a public URL.

## The guardrail that will win you the interview

Build a **citation verifier**: a deterministic check that every policy passage the model quotes actually appears in the retrieved chunks, string matched, not judged by another model. Any letter containing an unverifiable citation is blocked from output and routed to human review. Then publish your hallucinated-citation rate as a hard number.

Almost nobody building portfolio projects does this. It is the single clearest signal that you think about LLMs as an engineer rather than as a user.

## Numbers to publish in the README

- Classification accuracy against a 50 claim golden set, broken down per category
- Hallucinated citation rate, target zero
- Cost per claim in dollars
- p95 latency, single claim
- Throughput, claims per minute, async versus sequential
- Percentage auto drafted versus escalated to human

A README with measured numbers beats a README with adjectives, every time.

## Build order

**Today, the spine.** Warmup exercises, denial classifier with structured output, policy corpus ingested into pgvector, retrieval returning citations, first version of the agent graph, twenty eval cases in pytest. Today gets you a working vertical slice, not the whole system.

**Week 2.** Citation verifier, PHI gate, expected recovery ranking, LangGraph human in the loop routing.

**Week 3.** FastAPI, async batch, Docker, deploy, Langfuse tracing, cost and latency dashboard.

**Week 4.** Expand the golden set to 200 cases, LLM as judge for letter quality, write the case study post, record a three minute demo video.

## Your two minute interview answer

"I built a claim denial triage system. It parses 835 remittance files, redacts PHI before anything reaches a model, classifies the denial against a taxonomy with validated structured output, and retrieves the governing Medicare policy using hybrid search, because pure vector search misses exact procedure codes. An agent decides whether to draft an appeal or escalate, based on confidence and dollar amount. Every citation in a generated letter is verified against retrieved source text, so the hallucinated citation rate is zero by construction. It runs at X cents per claim, p95 latency of Y seconds, and it ranks the queue by expected recovery so a billing team knows what to work first."

That answer contains a domain, a pipeline, a safety design, and four measured numbers. It is a different category of answer from "I made a RAG chatbot."


#RULES

Do not use IA to create the solution 