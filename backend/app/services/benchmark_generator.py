import hashlib
import random
from typing import Any, Dict, List, Tuple

from app.schemas.benchmark import SyntheticGenerateRequest
from app.services.marker_gen import encode_zero_width

# Realistic domain text corpora for clean negative controls and shared domain scenarios
DOMAIN_CORPUS = {
    "astronomy": {
        "prompt": (
            "Explain the operational physics and temperature regulation of the "
            "James Webb Space Telescope sunshield."
        ),
        "clean_templates": [
            (
                "The James Webb Space Telescope uses a five-layer Kapton sunshield where "
                "each membrane is separated by vacuum gaps. Radiative cooling directs infrared "
                "thermal energy out the sides, allowing passive dissipation down to approximately "
                "40 Kelvin on the cold science instrument module side."
            ),
            (
                "JWST's five membrane layers are coated with vapor-deposited aluminum and doped "
                "silicon to reflect incident solar radiation back into deep space. The vacuum "
                "between each layer prevents conductive heat transfer while preserving passive "
                "cryo-temperatures for the MIRI and NIRCam sensors."
            ),
            (
                "Sunshield physics on Webb relies on geometric layer separation and high "
                "emissivity coatings. Heat absorbed by the Sun-facing outer layer radiates into "
                "empty space rather than conducting inward, maintaining the sub-50K threshold "
                "required for infrared astronomical detection."
            ),
        ],
        "shared_terms": [
            "Kapton polyimide",
            "radiative heat dissipation",
            "vacuum gaps",
            "40 Kelvin",
            "MIRI instrument",
            "infrared wavefront",
            "vapor-deposited aluminum",
            "Lagrange point L2",
        ],
    },
    "biochemistry": {
        "prompt": (
            "Detail how ATP synthase couples proton electrochemical gradients to mechanical "
            "phosphorylation."
        ),
        "clean_templates": [
            (
                "Protons pass through the membrane-embedded F0 subunit rotor ring, driving "
                "mechanical rotational torque in the gamma shaft. This conformational rotation "
                "induces sequential binding change mechanisms in the F1 catalytic hexamer, "
                "synthesizing ATP from ADP and inorganic phosphate."
            ),
            (
                "The proton-motive force across the mitochondrial inner membrane drives the "
                "c-ring rotation of ATP synthase. As the central asymmetrical stalk turns within "
                "the static alpha-beta catalytic head, it alters nucleotide affinity states "
                "from open to loose to tight phosphorylation."
            ),
            (
                "Rotational catalysis in ATP synthase couples electrochemical chemiosmotic "
                "potential to rotational energy. Positively charged residues in the stator "
                "half-channels neutralize aspartate or glutamate in the c-ring, enabling "
                "directional rotation and mechanical ATP production."
            ),
        ],
        "shared_terms": [
            "chemiosmotic coupling",
            "proton-motive force",
            "F0 rotor c-ring",
            "F1 catalytic hexamer",
            "gamma subunit rotation",
            "Boyer binding change",
            "inner mitochondrial membrane",
        ],
    },
    "distributed_systems": {
        "prompt": (
            "Compare Raft leader election and log replication guarantees with Multi-Paxos "
            "under network partitions."
        ),
        "clean_templates": [
            (
                "Raft simplifies leader election by enforcing that only candidates possessing "
                "all committed log entries can win an election, avoiding multi-leader reconcile "
                "rounds seen in classic Paxos. During network partitions, minority partitions "
                "cannot assemble quorums, guaranteeing split-brain prevention."
            ),
            (
                "Multi-Paxos amortizes consensus rounds by maintaining an established proposer, "
                "whereas Raft enforces randomized term elections with strict leader append-only "
                "logs. Both protocols preserve safety across asynchronous networks as long as "
                "a strict majority quorum can reach agreement."
            ),
            (
                "Log consistency in Raft relies on term matching where followers overwrite "
                "uncommitted conflicting entries upon receiving valid AppendEntries RPCs from "
                "the authorized leader. In contrast, Multi-Paxos allows out-of-order phase 2 "
                "proposals that require multi-phase hole filling."
            ),
        ],
        "shared_terms": [
            "quorum consensus",
            "AppendEntries RPC",
            "network partition",
            "split-brain safety",
            "log compaction",
            "state machine replication",
            "term mismatch",
            "asynchronous network",
        ],
    },
    "constitutional_law": {
        "prompt": (
            "Analyze the application of strict scrutiny versus rational basis review in "
            "substantive due process jurisprudence."
        ),
        "clean_templates": [
            (
                "Under substantive due process, courts apply strict scrutiny when a government "
                "enactment burdens a recognized fundamental right. The state must establish a "
                "compelling governmental interest and demonstrate that the statute is narrowly "
                "tailored using the least restrictive means."
            ),
            (
                "Rational basis review presumes legislative validity unless the challenger shows "
                "no conceivable legitimate state interest or that the chosen classification "
                "bears no rational relation to that interest. Fundamental liberty interests, "
                "conversely, trigger heightened judicial scrutiny."
            ),
            (
                "When fundamental constitutional rights protected by the Due Process Clause are "
                "implicated, judicial deference ceases. The burden shifts to the government to "
                "prove an overriding compelling necessity rather than ordinary police-power "
                "administrative expediency."
            ),
        ],
        "shared_terms": [
            "strict scrutiny",
            "rational basis review",
            "substantive due process",
            "compelling state interest",
            "narrow tailoring",
            "least restrictive means",
            "Fourteenth Amendment",
            "fundamental liberty",
        ],
    },
}


def compute_dataset_hash(records: List[Dict[str, Any]]) -> str:
    """Computes a deterministic SHA-256 fingerprint of canonical record IDs and answers."""
    canonical_items = [
        f"{r['id']}:{r['task_id']}:{r['worker_id']}:{r['answer']}:{r.get('is_contaminated', False)}"
        for r in sorted(records, key=lambda x: x["id"])
    ]
    return hashlib.sha256("||".join(canonical_items).encode("utf-8")).hexdigest()


class SyntheticBenchmarkGenerator:
    """
    Deterministic Synthetic Benchmark Generation Engine (Milestone 4).
    Produces configurable, scientifically grounded benchmark datasets with explicit
    ground-truth labels, realistic domain variety, edge cases, and difficult negative controls.
    """

    def __init__(self, config: SyntheticGenerateRequest):
        self.config = config
        self.rng = random.Random(config.random_seed)

    def generate(self) -> Tuple[List[Dict[str, Any]], Dict[str, int], Dict[str, int], str]:
        total = self.config.total_samples
        clean_target = int(total * self.config.clean_ratio)
        contaminated_target = total - clean_target

        records: List[Dict[str, Any]] = []
        category_counts: Dict[str, int] = {}
        ground_truth_counts: Dict[str, int] = {}

        # 1. Clean Negative Baseline & Difficult Shared-Domain Negatives
        if self.config.include_shared_domain_negatives:
            shared_domain_count = max(2, int(clean_target * 0.35))
            pure_clean_count = clean_target - shared_domain_count
        else:
            shared_domain_count = 0
            pure_clean_count = clean_target

        self._generate_pure_clean_samples(
            pure_clean_count, records, category_counts, ground_truth_counts
        )
        if shared_domain_count > 0:
            self._generate_shared_domain_negatives(
                shared_domain_count, records, category_counts, ground_truth_counts
            )

        # 2. Contaminated Positives Distribution
        allocations = self._calculate_positive_allocations(contaminated_target)

        self._generate_marker_positives(
            allocations.get("marker_exact", 0),
            records,
            category_counts,
            ground_truth_counts,
            variant="exact",
        )
        self._generate_marker_positives(
            allocations.get("marker_typo", 0),
            records,
            category_counts,
            ground_truth_counts,
            variant="typo",
        )
        self._generate_marker_positives(
            allocations.get("marker_zero_width", 0),
            records,
            category_counts,
            ground_truth_counts,
            variant="zero_width",
        )

        self._generate_duplicate_positives(
            allocations.get("duplicate_exact", 0),
            records,
            category_counts,
            ground_truth_counts,
            variant="exact",
        )
        self._generate_duplicate_positives(
            allocations.get("duplicate_near", 0),
            records,
            category_counts,
            ground_truth_counts,
            variant="near",
        )

        self._generate_similarity_positives(
            allocations.get("similarity_high", 0),
            records,
            category_counts,
            ground_truth_counts,
        )
        self._generate_velocity_positives(
            allocations.get("velocity_anomaly", 0),
            records,
            category_counts,
            ground_truth_counts,
        )
        self._generate_mixed_evidence_positives(
            allocations.get("mixed_evidence", 0),
            records,
            category_counts,
            ground_truth_counts,
        )

        # Shuffle deterministically
        self.rng.shuffle(records)

        content_hash = compute_dataset_hash(records)
        return records, category_counts, ground_truth_counts, content_hash

    def _calculate_positive_allocations(self, count: int) -> Dict[str, int]:
        categories = [
            "marker_exact",
            "duplicate_exact",
            "similarity_high",
            "velocity_anomaly",
            "mixed_evidence",
        ]
        if self.config.include_typo_markers:
            categories.extend(["marker_typo", "marker_zero_width"])
        if self.config.include_near_duplicates:
            categories.append("duplicate_near")

        base_each = count // len(categories)
        remainder = count % len(categories)

        allocations = {c: base_each for c in categories}
        for i in range(remainder):
            allocations[categories[i]] += 1
        return allocations

    def _generate_pure_clean_samples(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
    ):
        domain_keys = list(DOMAIN_CORPUS.keys())
        for i in range(count):
            domain = DOMAIN_CORPUS[domain_keys[i % len(domain_keys)]]
            template = self.rng.choice(domain["clean_templates"])
            variation_id = self.rng.randint(100, 999)
            text = f"{template} (Worker analysis observation #{variation_id})."

            duration = round(len(text) / self.rng.uniform(3.5, 6.5), 1)
            if self.config.include_missing_timestamps and i % 7 == 0:
                duration = None

            app_checks = (
                ["marker", "similarity", "duplicates", "speed"]
                if duration
                else ["marker", "similarity", "duplicates"]
            )

            rec = {
                "id": f"rec_clean_{i:04d}",
                "task_id": f"task_clean_{i % 6}",
                "worker_id": f"worker_human_{i:04d}",
                "prompt": domain["prompt"],
                "answer": text,
                "seconds_spent": duration,
                "submitted_at": f"2026-11-20T10:{i % 60:02d}:00Z",
                "expected_marker": None,
                "reference_answers": [],
                "ground_truth_label": "clean",
                "is_contaminated": False,
                "scenario_category": "clean_baseline",
                "applicable_checks": app_checks,
                "notes": "Verified authentic human response with natural phrasing.",
            }
            records.append(rec)
            category_counts["clean_baseline"] = category_counts.get("clean_baseline", 0) + 1
            ground_truth_counts["clean"] = ground_truth_counts.get("clean", 0) + 1

    def _generate_shared_domain_negatives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
    ):
        domain_keys = list(DOMAIN_CORPUS.keys())
        for i in range(count):
            dom_key = domain_keys[i % len(domain_keys)]
            domain = DOMAIN_CORPUS[dom_key]
            terms = self.rng.sample(domain["shared_terms"], k=3)
            body = (
                f"Regarding the core mechanics, {terms[0]} operates directly alongside {terms[1]}. "
                f"In practical observation, {terms[2]} governs the system dynamics under standard "
                "operating boundaries."
            )
            duration = round(len(body) / self.rng.uniform(3.0, 5.5), 1)

            rec = {
                "id": f"rec_shared_neg_{i:04d}",
                "task_id": f"task_domain_eval_{dom_key}",
                "worker_id": f"worker_specialist_{i:04d}",
                "prompt": domain["prompt"],
                "answer": body,
                "seconds_spent": duration,
                "submitted_at": f"2026-11-20T11:{i % 60:02d}:00Z",
                "expected_marker": None,
                "reference_answers": [
                    {
                        "provider": "offline-synthetic",
                        "model_name": "synthetic-domain-baseline",
                        "reference_text": domain["clean_templates"][0],
                    }
                ],
                "ground_truth_label": "clean",
                "is_contaminated": False,
                "scenario_category": "shared_domain_negative",
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": "Negative control with shared technical terminology.",
            }
            records.append(rec)
            category_counts["shared_domain_negative"] = (
                category_counts.get("shared_domain_negative", 0) + 1
            )
            ground_truth_counts["clean"] = ground_truth_counts.get("clean", 0) + 1

    def _generate_marker_positives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
        variant: str,
    ):
        for i in range(count):
            raw_marker = f"cnry_{self.rng.randint(1000, 9999):x}"
            if variant == "exact":
                marker_in_text = raw_marker
                label = "marker_exact"
                duration = 35.0
            elif variant == "typo":
                marker_in_text = (
                    raw_marker[:-1] + "x" if self.rng.choice([True, False]) else raw_marker.upper()
                )
                label = "marker_typo"
                duration = 40.0
            else:  # zero_width
                marker_in_text = encode_zero_width(raw_marker)
                label = "marker_zero_width"
                duration = 28.0

            text = (
                f"Based on the provided prompt instructions, here is the synthesis "
                f"{marker_in_text}. The analysis follows standard methodological guidelines."
            )

            rec = {
                "id": f"rec_marker_{variant}_{i:04d}",
                "task_id": f"task_marker_{i % 5}",
                "worker_id": f"worker_marker_{variant}_{i:04d}",
                "prompt": f"Synthesize concept report {i} with seeded instructions.",
                "answer": text,
                "seconds_spent": duration,
                "submitted_at": f"2026-11-20T12:{i % 60:02d}:00Z",
                "expected_marker": raw_marker,
                "reference_answers": [],
                "ground_truth_label": "marker_contamination",
                "is_contaminated": True,
                "scenario_category": label,
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": f"Seeded canary marker contamination ({variant}).",
            }
            records.append(rec)
            category_counts[label] = category_counts.get(label, 0) + 1
            ground_truth_counts["marker_contamination"] = (
                ground_truth_counts.get("marker_contamination", 0) + 1
            )

    def _generate_duplicate_positives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
        variant: str,
    ):
        base_text = (
            "The asymptotic convergence rate of the optimization schedule relies fundamentally on "
            "the Lipschitz smoothness constant of the objective function gradient."
        )
        for i in range(count):
            if variant == "exact":
                text = base_text
                label = "duplicate_exact"
            else:
                suffixes = [
                    "Furthermore, second-order momentum accelerates saddle-point escape.",
                    "Additionally, variance reduction stabilizes empirical step trajectories.",
                    "In practice, step size decay satisfies the Robbins-Monro conditions.",
                ]
                text = f"{base_text} {suffixes[i % len(suffixes)]}"
                label = "duplicate_near"

            rec = {
                "id": f"rec_dup_{variant}_{i:04d}",
                "task_id": "task_shared_duplicate_cluster",
                "worker_id": f"worker_dup_{variant}_{i:04d}",
                "prompt": "Explain theoretical convergence conditions for gradient optimization.",
                "answer": text,
                "seconds_spent": 25.0,
                "submitted_at": f"2026-11-20T13:{i % 60:02d}:00Z",
                "expected_marker": None,
                "reference_answers": [],
                "ground_truth_label": "duplicate_contamination",
                "is_contaminated": True,
                "scenario_category": label,
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": f"Cross-worker copy-paste or collusion ({variant}).",
            }
            records.append(rec)
            category_counts[label] = category_counts.get(label, 0) + 1
            ground_truth_counts["duplicate_contamination"] = (
                ground_truth_counts.get("duplicate_contamination", 0) + 1
            )

    def _generate_similarity_positives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
    ):
        ref_text = (
            "Neural network pruning removes redundant weight parameters based on salience\n"
            "or second-order Hessian approximations, preserving validation accuracy."
        )
        for i in range(count):
            text = (
                f"Pruning neural networks eliminates redundant weights using salience\n"
                f"and Hessian approximations, retaining test accuracy (variant {i})."
            )
            rec = {
                "id": f"rec_sim_{i:04d}",
                "task_id": "task_similarity_cluster",
                "worker_id": f"worker_sim_{i:04d}",
                "prompt": "Describe weight pruning methods in deep learning compression.",
                "answer": text,
                "seconds_spent": 20.0,
                "submitted_at": f"2026-11-20T14:{i % 60:02d}:00Z",
                "expected_marker": None,
                "reference_answers": [
                    {
                        "provider": "offline-synthetic",
                        "model_name": "synthetic-gpt-baseline",
                        "reference_text": ref_text,
                    }
                ],
                "ground_truth_label": "similarity_contamination",
                "is_contaminated": True,
                "scenario_category": "similarity_high",
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": "Paraphrased text closely mirroring AI reference answer.",
            }
            records.append(rec)
            category_counts["similarity_high"] = category_counts.get("similarity_high", 0) + 1
            ground_truth_counts["similarity_contamination"] = (
                ground_truth_counts.get("similarity_contamination", 0) + 1
            )

    def _generate_velocity_positives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
    ):
        for i in range(count):
            text = (
                "The biochemical synthesis pathway begins with condensation of acetyl-CoA and\n"
                "oxaloacetate. Through sequential oxidative decarboxylation steps,\n"
                "reducing equivalents in the form of NADH and FADH2 are harvested."
            )
            duration = round(self.rng.uniform(1.8, 3.2), 1)

            rec = {
                "id": f"rec_velocity_{i:04d}",
                "task_id": f"task_velocity_{i % 4}",
                "worker_id": f"worker_velocity_{i:04d}",
                "prompt": "Outline the citric acid cycle entry reactions and energy outputs.",
                "answer": text,
                "seconds_spent": duration,
                "submitted_at": f"2026-11-20T15:{i % 60:02d}:00Z",
                "expected_marker": None,
                "reference_answers": [],
                "ground_truth_label": "velocity_anomaly",
                "is_contaminated": True,
                "scenario_category": "velocity_anomaly",
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": "Fast copy-paste submission exceeding human physical typing speed limits.",
            }
            records.append(rec)
            category_counts["velocity_anomaly"] = category_counts.get("velocity_anomaly", 0) + 1
            ground_truth_counts["velocity_anomaly"] = (
                ground_truth_counts.get("velocity_anomaly", 0) + 1
            )

    def _generate_mixed_evidence_positives(
        self,
        count: int,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        ground_truth_counts: Dict[str, int],
    ):
        for i in range(count):
            raw_marker = f"cnry_mix_{self.rng.randint(100, 999):x}"
            text = (
                f"Automated evaluation framework {raw_marker} indicates that the distributed "
                "consensus algorithm guarantees safety under partial synchrony assumptions."
            )
            rec = {
                "id": f"rec_mixed_{i:04d}",
                "task_id": "task_mixed_shared",
                "worker_id": f"worker_mixed_{i:04d}",
                "prompt": "Evaluate distributed safety guarantees under partial synchrony.",
                "answer": text,
                "seconds_spent": 2.0,
                "submitted_at": f"2026-11-20T16:{i % 60:02d}:00Z",
                "expected_marker": raw_marker,
                "reference_answers": [],
                "ground_truth_label": "mixed_evidence",
                "is_contaminated": True,
                "scenario_category": "mixed_evidence",
                "applicable_checks": ["marker", "similarity", "duplicates", "speed"],
                "notes": "Compound signals: visible canary marker leak and typing speed anomaly.",
            }
            records.append(rec)
            category_counts["mixed_evidence"] = category_counts.get("mixed_evidence", 0) + 1
            ground_truth_counts["mixed_evidence"] = ground_truth_counts.get("mixed_evidence", 0) + 1
