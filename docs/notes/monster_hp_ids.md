# Monster HP over 65535 and 9-bit monster ids (P3 M0 survey, 2026-12-08)

## Battle object record ($2000 + n * $80, 128 bytes)

- Copied whole to the attacker ($2680) and target ($2700) buffers and back
  (attack.asm, magic.asm; CopyObj battle.asm), so a new byte follows.
- Never referenced: +$43-$4F, +$57-$5F, +$62-$6F, +$71, +$72, +$74-$7F.
  InitRAM clears $2000-$397D at battle start. +$30-$3F mirror the saved
  character data (written back after battle): monsters only.
- ff4u: +$71 = current HP bits 16-23, +$72 = max HP bits 16-23.

## HP sites (current +$07, max +$09)

| Kind | Sites | ff4u |
|---|---|---|
| damage / heal, death, max cap, critical status | damage.asm ApplyDmg | BtlApplyHp9 (24 bits) |
| set to 0 when dead | attack.asm UpdateDead (x2) | +$71 cleared |
| full restore (cur = max) | magic.asm Life, Elixir, revive monster, ActivateMonster | +$72 copied to +$71 |
| set small | magic.asm tornado (1-9), Life (vitality x 5) | +$71 cleared; tornado always applies above $FFFF |
| amount = max - cur | magic.asm RestoreHP, Hug | HpDiffA4 (at most 9999) |
| fractions | magic.asm effect $1E (max / n), Remedy (max / 10), Absorb (cur / 3), poison (max / 8, timer.asm), effect $14 and Explode (attacker HP) | operands at most $FFFF (TgtMax3945, TgtCur3945, ObjMaxSat, AtkHp3945, AtkHpSat); the results were capped at 9999 already (Explode is uncapped without BUGFIX_REV1) |
| display | Libra (magic.asm), Peep (cmd.asm): message variables $359A/$359D, 3 bytes | bits 16-23 filled in (the VWF number prints 6 digits) |
| AI condition "target HP" | ai_cond.asm AICond_01 (16-bit thresholds, $FFFF = HP is max) | above $FFFF counts as above any threshold; "is max" compares bits 16-23 |
| character only | init.asm critical/dead at load, Sylph, Dark Wave, regen, ValidateDeadCharHP | none needed |
| monster init | init.asm InitMonster: HP from MonsterProp +1/+2, MP = HP >> 4 | bits 16-23 come with the new monster records (M1) |

The damage buffer ($34D4) keeps 14-bit amounts (bit 15 heal, bit 14
miss) capped at 9999: unchanged.

## Monster ids

- Formations: BattleProp, 8 bytes x 512 (+0 flags, +1-+3 the three monster
  types, $FF none, +4 counts, +5 positions, +6 music/flags, +7 cursor).
  No spare bits: a 9th bit needs a parallel table. The battle id is
  already 9 bits ($1800, $1801 bit 0).
- Copies: $29AD-$29AF and $29B1-$29B3 ($FF ends); $29B5/$29BD hold type
  slots, not ids; InitMonster takes $BB/$BC (already 16 bits); $358B /
  $3588 per type slot (XP, gil).
- $FF means "none" in these lists: new monster ids must not have a low
  byte of $FF (ff4u: $100 + (GBA id - 224), $100-$13A).
- Indexed by monster id: MonsterPropPtrs (224), MonsterXP and MonsterGil
  (224 x 2; win.asm, DropGil), MonsterGfxProp (256 x 4; btlgfx ppu.asm),
  MonsterName (224 x 8; btlgfx TextCmd_0c, BtlSpanMonster),
  LongMonsterName (224), AICond_04 (8-bit parameter).
- Not indexed by monster id: MonsterItems (item set in +$73),
  MonsterStats / MonsterAgility (MonsterProp bytes), AI scripts
  (MonsterProp byte 8), palettes (MonsterGfxProp).
