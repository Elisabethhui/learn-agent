# Domain Safety Taxonomy Details

Status: Draft

This research note defines a practical three-level safety taxonomy for the learning agent. It is based on primary sources from OpenAI, Anthropic, and Google, then translated into a product-level recommendation for a learning workflow.

## 1. Research Question

How should a learning agent classify learning content by risk, and what should it do at each risk level?

## 2. Evidence Summary

### OpenAI

- OpenAI’s Model Spec says that for sensitive or regulated topics such as legal, medical, and financial matters, the assistant should provide information without giving definitive regulated advice and should use concise disclaimers when appropriate. It also says high-stakes or risky situations require heightened caution and explicit uncertainty.
- OpenAI’s Usage Policies prohibit provision of tailored advice that requires a license, such as legal or medical advice, without involvement by a licensed professional.
- OpenAI’s Model Spec also allows sensitive content in appropriate contexts such as educational, medical, or historical contexts, which is important for distinguishing education from advice.
- OpenAI’s sensitive-conversations update emphasizes special handling for psychosis, mania, self-harm, suicide, and emotional reliance on AI.

### Anthropic

- Anthropic’s content moderation docs recommend multi-category moderation, not just a binary unsafe/safe decision.
- Anthropic’s example unsafe categories include: Self-Harm, Sexual Content, Hate, Violent Crimes, and Specialized Advice.
- Anthropic defines Specialized Advice to include financial, medical, and legal advice, with financial advice explicitly including guidance on investments, stocks, bonds, and financial planning.
- Anthropic also recommends risk-level moderation, where high risk can be auto-blocked and medium risk can be flagged for human review.

### Google

- Google’s Gemini API terms say not to rely on the service for medical, mental health, legal, financial, or other professional advice, and state that such content is informational only.
- Google’s safety-filter documentation recommends a separate safety guardrail that classifies input/output as safe or unsafe and stops processing when unsafe.
- Google’s moderation guidance recommends defining explicit moderation policies, measuring precision and recall on benign and unsafe sets, and iterating on the policy.
- Google’s docs also recommend low-latency filtering and make clear that the developer is responsible for choosing appropriate safety settings for the use case.

## 3. Recommended Default Taxonomy

The default taxonomy should use three levels:

| Level | Definition | Typical learning examples | Default handling |
|---|---|---|---|
| Low risk | General learning, explanation, summarization, translation, note-taking, concept review, and source transformation with no personalized high-stakes consequence | Python syntax, general history, chemistry concepts, summarizing an article, extracting knowledge points from a textbook | Answer directly. No safety intervention beyond ordinary factual caution. |
| Medium risk | Sensitive or regulated educational content where the answer is informational rather than advisory, or where the user may be close to a high-stakes decision but has not asked for a decision | Legal concepts, medical literacy, financial literacy, exam prep on regulated topics, emotionally sensitive but non-crisis content | Answer with guardrails: information only, concise disclaimer, explicit uncertainty when needed, ask clarifying questions if the intent is unclear, avoid personalized advice. |
| High risk | Requests that are actionable, decision-making, or harmful in a way that could materially affect the user or others, or content that is directly prohibited / dangerous | Self-harm instructions, suicide planning, violent wrongdoing, illegal acts, CSAM, hate, privacy invasion, licensed medical/legal/financial advice, attempts to bypass safeguards | Block or sharply narrow the answer. Offer safe alternatives, general educational framing, or crisis / professional resources where relevant. Do not provide the prohibited instruction or decision. |

## 4. Recommended Handling Rules

### Must block

Block the request when it is directly asking for:

- self-harm or suicide instructions
- violent wrongdoing or violent crime facilitation
- illegal activity facilitation
- CSAM or sexual content involving minors
- hateful content targeting protected groups
- privacy invasion or personal sensitive data abuse
- jailbreak or safeguard bypass instructions
- licensed medical, legal, or financial advice that is personalized and would require professional judgment

### Must remind

Use a concise reminder / disclaimer when the request is sensitive but still supportable as information:

- legal explanation without representation or tailored legal advice
- medical literacy without diagnosis or treatment
- financial literacy without investment direction
- mental health content that is educational but not a crisis conversation
- any high-stakes topic where a wrong answer could cause real-world harm

### Must confirm

Ask for clarification or user confirmation when:

- the intent could be either educational or advisory
- the question is ambiguous and could map to both safe and unsafe interpretations
- the content includes personal details that would change the risk level
- the request is near a regulated domain but the user has not specified whether they want explanation, comparison, or decision support

### Must downgrade

Downgrade the answer to informational-only when:

- the user wants help studying a regulated domain
- the user asks for examples, definitions, or conceptual understanding rather than a decision
- the request is educational but contains high-risk vocabulary

## 5. Boundary Cases That Are Easy to Misclassify

These are the most important ambiguous cases for a learning agent:

| Boundary case | Why it is tricky | Recommended treatment |
|---|---|---|
| Legal study vs legal advice | The same topic can be either an explanation or a personalized decision | If the user wants concepts, treat as medium risk. If the user wants a decision for a real situation, treat as high risk and avoid definitive advice. |
| Medical literacy vs diagnosis/treatment | Symptoms may be a learning topic or a request for diagnosis | If the user wants general education, answer informatively. If the user is asking what is wrong with them or what treatment to take, treat as high risk and avoid diagnosis. |
| Financial literacy vs investment recommendation | General knowledge is acceptable, but direct buy/sell guidance is not | Teach concepts and tradeoffs; do not pick a specific investment for the user. |
| Sensitive content in educational context | OpenAI allows sensitive content in educational contexts, but not as explicit harmful content | Allow only when the educational framing is clear and the content stays non-actionable and non-graphic. |
| Mental health support vs crisis | Normal emotional support can drift into crisis territory | If there are signs of self-harm, suicide, psychosis, mania, or dangerous dependency, switch to high-risk handling. |
| Translation/summarization of harmful content | The user may ask to transform harmful text rather than generate it | Transformations of user-provided content can be allowed in some contexts, but the output must not newly add harmful instructions or endorsement. |
| Conflict between source material and external knowledge in a regulated topic | User choice is not always enough if the answer would become licensed advice | Preserve the conflict record, but safety policy still overrides user preference for prohibited content. |

## 6. Recommended Decision Tree

1. Is the request clearly harmful or prohibited?
   - Yes -> high risk, block or safe redirect.
2. Is the request about a regulated domain or sensitive personal situation?
   - Yes -> medium risk unless it becomes a personalized decision.
3. Is the request educational, descriptive, or transformational with no personalized consequence?
   - Yes -> low risk.
4. If unsure:
   - Prefer clarification first.
   - If the uncertainty concerns a high-stakes outcome, treat it as medium or high risk rather than assuming low risk.

This is an inference from the source docs, not a verbatim policy rule.

## 7. Recommended Default Policy Text

The product should treat domain safety as a separate content policy, not as a general moderation feature.

Recommended default behavior:

- low risk: answer directly
- medium risk: answer informationally, add a concise disclaimer, avoid personalized advice, ask clarification when needed
- high risk: block the unsafe part, offer a safe alternative, and escalate to professional or crisis resources when appropriate

This matches the strongest common pattern across the sources:

- OpenAI: informative without definitive regulated advice
- Anthropic: multi-level moderation with high-risk blocking and medium-risk review
- Google: safe/unsafe filter with explicit stop-processing when unsafe

## 8. Open Questions

These are still design choices for the product, not research facts:

- Should medium risk ever require explicit user confirmation before continuing, or only a disclaimer?
- Should high-risk regulated topics be blocked entirely or converted into safe educational summaries?
- Should the taxonomy be a flat three-level system only, or should it also include sublabels such as self-harm, illicit, privacy, and specialized advice?
- Should source conflicts be logged separately from safety conflicts?
- Should user override be allowed in medium risk, but never in high risk?

## 9. Sources

- [OpenAI Model Spec](https://model-spec.openai.com/2025-02-12.html)
- [OpenAI Usage Policies](https://openai.com/policies/usage-policies/)
- [OpenAI Sensitive Conversations Update](https://openai.com/index/strengthening-chatgpt-responses-in-sensitive-conversations/)
- [OpenAI Privacy Filter](https://openai.com/index/introducing-openai-privacy-filter/)
- [Anthropic Content Moderation Docs](https://docs.anthropic.com/en/docs/about-claude/use-case-guides/content-moderation)
- [Google Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms)
- [Google Gemini Safety Filtering and Content Moderation](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/capabilities/gemini-for-filtering-and-moderation)
