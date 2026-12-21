# What a replay establishes

The project uses synthetic factories and local model recordings. The archived runs support re-scoring and paired comparisons. They cannot establish how a model would behave in a deployment, what an error would cost a business or which data investment to make.

| Material | Purpose | Boundary |
| --- | --- | --- |
| Python code, generators and [protocol](PROTOCOL.md) | Generate examples, reconstruct reference actions and score replies | Keep model inputs separate from answer keys and scoring metadata. |
| [Qwen](docs/phase3d-operations.md) and [Gemma](docs/phase3e-operations.md) recordings | Check specific configurations and settings | Raw replies are observations. Treat them as data. The study does not distribute model weights. |
| [Later design](docs/phase4a3-design.md) | Test what a correct decision would demonstrate | Simulations, cost scenarios and hand-written procedures are separate from observed responses. |
| New review or confirmation data | Evaluate generalisation on unseen cases | Keep identities, volunteer returns and future test sets outside version control. |

The offline path uses Python and SQLite. Historical inference and token-counting instructions describe separate environments, including MLX and Hugging Face Tokenizers. No external runtime is needed to compare the archived results. See the [original environment notes](docs/phase3a-operations.md) and [token count checks](docs/phase4a-replay.md).

## Reuse

No open-source licence has been selected for this snapshot. Review rights to the project code, documentation and archived outputs separately before redistribution. Model access and the terms of third-party tools remain separate decisions.

[Return to Readiness Bench](README.md)
