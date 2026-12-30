# Agent intelligence

Agent Studio includes system instructions, role and personality. The API combines these with conversation history and relevant reference excerpts when preparing a reply.

## Knowledge

Edit an agent and enter one reference document per line. Up to 50 documents of 12,000 characters each can be saved in the agent configuration. Retrieval splits documents into overlapping chunks and ranks them by TF-IDF cosine similarity. Set the reference chunk count to zero to disable retrieval. Replies are prompted to cite document and chunk numbers. Retrieval is lexical and does not use embeddings or a vector database.

## Routing and caching

An optional alternate provider and model can be selected for messages at or above the configured character threshold. An explicit provider override in the execute request takes precedence. Providers must already be configured on the server.

Set a cache lifetime to enable response reuse for zero-temperature requests. The bounded cache is local to each API process and expires entries after the configured lifetime. It is cleared on restart. Keys include the user, agent, prompt and generation settings. Cache hits record zero provider tokens.

## Activity and evaluation

Chat activity includes the selected provider and model, token counts, duration, cache status and retrieved chunk count. Existing conversation history retains the original question and answer.

For a simple offline phrase-coverage check, run the following from apps/api.

    python -m app.evaluate ../../docs/examples/answer-evals.jsonl

Each JSONL record contains an answer and a list of expected phrases. This check measures literal phrase coverage and cannot establish factual accuracy or overall answer quality. Replace the sample records with representative saved answers.

## Scope

These features use the existing agent configuration JSON and require no database migration. MCP integration, tool permissions and guardrails remain unimplemented.
