# Table Lookup QA 실패 분석

소스: `submission/rag_results_nojudge_after_fix.json`

실패 총 6개

## eval_000026

**Question**: What does circuit breaker CB1 protect?

**Gold**: ['chunk_refined_002678']

**Retrieved**: ['chunk_000475', 'chunk_001904', 'chunk_002018', 'chunk_000473', 'chunk_000474']

**CB ID**: CB1

**Corpus CB 매칭 청크**:

- `chunk_000475` | type=text | `Circuit Breakers: electrical components they protect. Circuit Breaker Rating Cir`
- `chunk_001464` | type=troubleshooting_text | `J6-18 Sqge Act 1: Battery Positive + Battery Negative - Combo Module (Water Pick`
- `chunk_001773` | type=troubleshooting_text | `Can (-) J3-2: Battery Positive + Battery Negative - Twisted Pair GRN YEL MTR MTR`
- `chunk_001863` | type=troubleshooting_text | `Initial Can Troubleshooting: CB1 60A Water pickup module CB2 - Not used CB3 35A `
- `chunk_001904` | type=troubleshooting_text | `Troubleshooting: 8. Ensure wire connections at the 60-Amp circuit breaker circui`

## eval_000028

**Question**: What does circuit breaker CB3A protect?

**Gold**: ['chunk_refined_002687']

**Retrieved**: ['chunk_000475', 'chunk_002018', 'chunk_001904', 'chunk_000473', 'chunk_002023']

**CB ID**: CB3A

**Corpus CB 매칭 청크**:

- `chunk_000475` | type=text | `Circuit Breakers: electrical components they protect. Circuit Breaker Rating Cir`
- `chunk_refined_002687` | type=table_row | `CB3A | 20A | Side brush sweep module (Option)`

## eval_000029

**Question**: What does circuit breaker CB3B protect?

**Gold**: ['chunk_refined_002688']

**Retrieved**: ['chunk_000475', 'chunk_002018', 'chunk_001904', 'chunk_002023', 'chunk_000473']

**CB ID**: CB3B

**Corpus CB 매칭 청크**:

- `chunk_000475` | type=text | `Circuit Breakers: electrical components they protect. Circuit Breaker Rating Cir`
- `chunk_001414` | type=troubleshooting_text | `Can- J2-2: Encoder MTR MTR Side Scrub Brush Actuator Extend Limit Sw. Retract Li`
- `chunk_001611` | type=troubleshooting_text | `2/Red-Tan: (CONVENTIONAL) (S/N 014000- ) Battery Positive + Battery Negative - S`
- `chunk_refined_002688` | type=table_row | `CB3B | 35A | Side scrub brush module (Option)`

## eval_000030

**Question**: What does circuit breaker CB4 protect?

**Gold**: ['chunk_refined_002689']

**Retrieved**: ['chunk_000475', 'chunk_002018', 'chunk_001904', 'chunk_002023', 'chunk_000474']

**CB ID**: CB4

**Corpus CB 매칭 청크**:

- `chunk_000475` | type=text | `Circuit Breakers: electrical components they protect. Circuit Breaker Rating Cir`
- `chunk_001369` | type=troubleshooting_text | `32/Brn: P2-1 (B-) Post CAN (-) J1-2 CAN + J1-1 CAN GND J1-3 CAN +12V J1-4 CB4`
- `chunk_001428` | type=troubleshooting_text | `Can Gnd: POWER UP ON (S/N 000000-010999) + - E-Stop Switch CAN +12 V J1-4 J1-1 J`
- `chunk_001437` | type=troubleshooting_text | `Can Gnd: POWER UP ON (S/N 014000- ) + - E-Stop Switch CAN +12 V J1-4 J1-1 J1-2 J`
- `chunk_001863` | type=troubleshooting_text | `Initial Can Troubleshooting: CB1 60A Water pickup module CB2 - Not used CB3 35A `

## eval_000031

**Question**: What does circuit breaker CB5 protect?

**Gold**: ['chunk_refined_002690']

**Retrieved**: ['chunk_000475', 'chunk_001906', 'chunk_002023', 'chunk_002018', 'chunk_001904']

**CB ID**: CB5

**Corpus CB 매칭 청크**:

- `chunk_001906` | type=troubleshooting_text | `Troubleshooting: 10. Ensure wire connections at the 2.5-Amp circuit breaker (CB5`
- `chunk_refined_002690` | type=table_row | `CB5 | 2.5A | Water pick up module`

## eval_000033

**Question**: What does circuit breaker CB7B protect?

**Gold**: ['chunk_refined_002692']

**Retrieved**: ['chunk_000476', 'chunk_000475', 'chunk_002018', 'chunk_002023', 'chunk_001904']

**CB ID**: CB7B

**Corpus CB 매칭 청크**:

- `chunk_000476` | type=procedure | `Circuit Breakers: 2.5A Scrub module CB7A - Not Used CB7B`
- `chunk_refined_002692` | type=table_row | `CB7B | 2.5A | Pre-Sweep module (Option)`

