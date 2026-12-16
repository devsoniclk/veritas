import { createHash } from "crypto";

export interface VerifyInput {
  /** The inference output to verify */
  output: string;
  /** The expected commitment as a hex string */
  commitment: string;
  /** Optional: the model ID used for inference */
  modelId?: string;
  /** Optional: model parameters */
  params?: Record<string, unknown>;
  /** Optional: the input prompt */
  prompt?: string;
  /** Optional: on-chain anchor transaction hash */
  anchorTx?: string;
  /** Optional: chain for anchor verification ("base" or "solana") */
  chain?: "base" | "solana";
}

export interface VerifyResult {
  /** Whether verification passed */
  valid: boolean;
  /** List of checks that passed */
  checksPassed: string[];
  /** List of checks that failed */
  checksFailed: string[];
  /** Additional details */
  details: Record<string, unknown>;
}

/**
 * Compute the canonical commitment hash for an inference record.
 * Matches the Python CommitmentEngine.compute() output.
 */
export function computeCommitment(
  modelId: string,
  params: Record<string, unknown>,
  prompt: string,
  output: string
): Buffer {
  // Python sorts keys at every level, so sort recursively.
  const sorted = sortedStringify({ model: modelId, params, prompt, output });
  return createHash("sha256").update(sorted).digest();
}

/**
 * JSON.stringify, with every non-ASCII UTF-16 code unit written as \uXXXX,
 * to match Python's json.dumps(..., ensure_ascii=True).
 */
function asciiStringify(value: unknown): string {
  return String(JSON.stringify(value)).replace(
    /[\u0080-\uffff]/g,
    (ch) => "\\u" + ch.charCodeAt(0).toString(16).padStart(4, "0")
  );
}

function sortedStringify(obj: unknown): string {
  if (obj === null || typeof obj !== "object") {
    return asciiStringify(obj);
  }
  if (Array.isArray(obj)) {
    return `[${obj.map(sortedStringify).join(",")}]`;
  }
  const entries = Object.keys(obj as Record<string, unknown>)
    .sort()
    .map(
      (key) =>
        `${asciiStringify(key)}:${sortedStringify(
          (obj as Record<string, unknown>)[key]
        )}`
    );
  return `{${entries.join(",")}}`;
}

/**
 * Verify an inference output against a commitment.
 *
 * If modelId, params, and prompt are provided, recomputes the full commitment.
 * Otherwise, checks if SHA-256(output) matches the commitment.
 */
export async function verify(input: VerifyInput): Promise<VerifyResult> {
  const checksPassed: string[] = [];
  const checksFailed: string[] = [];
  const details: Record<string, unknown> = {};

  const commitmentBuf = Buffer.from(input.commitment, "hex");

  // Check 1: Commitment verification
  if (
    input.modelId !== undefined &&
    input.params !== undefined &&
    input.prompt !== undefined
  ) {
    const expected = computeCommitment(
      input.modelId,
      input.params,
      input.prompt,
      input.output
    );
    if (expected.equals(commitmentBuf)) {
      checksPassed.push("commitment:output_matches");
    } else {
      checksFailed.push("commitment:output_mismatch");
    }
  } else {
    // Fallback: just hash the output
    const outputHash = createHash("sha256")
      .update(input.output)
      .digest();
    if (outputHash.equals(commitmentBuf)) {
      checksPassed.push("commitment:output_hash_matches");
    } else {
      // A record commitment can't be checked without its full context,
      // so the output is unverified, not valid.
      checksFailed.push("commitment:not_verified");
      details.note = "Full verification requires modelId, params, and prompt";
      details.commitmentHex = input.commitment;
    }
  }

  // Check 2: Anchor verification (placeholder - would need HTTP client)
  if (input.anchorTx) {
    details.anchorTx = input.anchorTx;
    details.anchorNote =
      "On-chain anchor verification requires a node RPC endpoint";
  }

  return {
    valid: checksFailed.length === 0,
    checksPassed,
    checksFailed,
    details,
  };
}
