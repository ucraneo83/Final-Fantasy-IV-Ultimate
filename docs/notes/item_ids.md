# Item ids in FF4 (J 1.1): every holder and user (P3 I1 survey, 2026-12-08)

For the 9-bit item ids of docs/p3_plan.md. All changes go under
`.if ULTIMATE` (`make check` must keep matching the original).

## Where ids are kept

| RAM | Layout | 9th bit |
|---|---|---|
| inventory $1440-$149F | 48 x (id, qty); $149C = $FE sort, $149E = $FF trash (qty 1) | qty bit 7 (qty <= 99, bit 7 never used) |
| Fat Chocobo $1340-$143B | 126 x (id, qty) | qty bit 7 |
| character $1030-$1036 (+ n*$40) | head, body, arms (no qty), hand A id/qty ($33/$34), hand B id/qty ($35/$36) | hands: qty bit 7; head/body/arms: $103A bits 0-2 (never read or written; LoadCharProp zeroes $1037-$103F, so set it after) |
| battle inventory $7E:321A-32D9 | 48 x (flags, id, qty, spell); flags all used | qty bit 7 |
| battle equipped $7E:32DA-3301 | 5 chars x 2 hands x (flags, id, qty, spell) | qty bit 7 (flags bits 0-3 also free) |
| battle objects $2030-$2036 | copy of the record | as the record |
| spoils $1804-$180B | 8 ids | a mask byte (candidate $1815, to confirm) |
| $08FB (item given/selected), $C6 (monster chest), $359A (message variable), $2052 (item used), $26D2, $3580, $33C5, $34C8 | one byte each | a companion byte per variable |
| data: ShopProp, MonsterItems, map treasure triggers (+4), CharInitEquip, event args of $E0/$E1/$F7, auto-battle scripts | one byte | new encodings (treasure: trigger byte +3 bit 5 is free) |

## Hazards

- Low-byte sentinels: $00 empty, $60 empty-armour placeholder in battle
  (win.asm deletes $60 items on the way back), $FE sort, $FF trash or end
  of a shop. New ids must avoid low bytes $00, $60, $FE, $FF, and those
  tests must check bit 8.
- Quantity arithmetic: zero tests after dec/sbc, adc merges with the
  99-cap, quantity display: all must mask bit 7.
- 8-bit ranges everywhere: $01-$43 one-hand weapons, $44-$4C harps and
  two-handers, $4D-$53 bows, $54-$5F arrows, $61-$6C shields, $6D-$80 head,
  $81-$9B body, $9C-$AF arms, $B0+ consumables, $CE-$EA field-usable,
  $E7-$EA summon items, $EC+/$EE+ key items; single ids $19 Legend Sword,
  $4C Avenger, $C8 Crystal, $CA, $CE Potion, $D4 Phoenix Down, $DD Remedy,
  $ED Whistle.
- 8-bit multiply helpers: battle Mult8/LoadArrayItem, btlgfx Mult8 (id x 9
  for ItemName); menu Tax16 and `_9017` use $44 = 0 (a natural place for
  bit 8); btlgfx weapon animation lookups use A's high byte.

## Sites (file:line, by module)

Field: field.asm DebugInit 75, InitNewGame 496, BattleSub 985 ($C6),
ExecBattle 1052 ($1804); trigger.asm CheckTreasure 275-320, GiveItem
382-457; event.asm LoadCharProp 929, InitCharEquip 972-1000, EventCmd_e0
1290, EventCmd_e1 1300, EventCmd_f7 1602; window.asm ShowItemWindow 395,
UpdateItemText 837-1006, InitItemList 1012.

Menu: menu.asm `_9017` 2981-3053, Tax16 1613, ItemStatusMaskTbl 4247;
item.asm ItemMenu 59, DrawInventoryList 288-352, DrawItemSlot 357-431,
CheckCanUseItem 435-494, SelectItem2 548-670, ShowItemMessage 905, potion
effect 933 (hard-coded ItemProp+1), UseItem 1096, ItemEffect_d5.. 1181,
DrawItemDesc 1214, ItemEffect_e2.. 1311, ItemEffect_e7.. 1371,
SortInventory 1464; sort.asm SortItems 18-108; equip.asm 198-222, 301,
430, 470-539 (CheckItemEquip, Check*ID), CheckItemSlot 543, EquipItem
630-800, FindItem 808, CheckItemArrows 835, CheckClassEquip 864; shop.asm
BuyItem 217/594, LoadShopList 292-404, 633, ConfirmSell 857-1040;
fat_choco.asm 196, 304, 434-504, 604; treasure.asm 16-58, 162-226,
439-505.

Battle: init.asm InitObjects 164-275, LoadEquipProp 687-800; battle.asm
Mult8 615, LoadArrayItem 702; equip.asm 184, 413-433, 586, CopyEquip 812;
char.asm UpdateEnabledItems 16, CheckCanUseItem 69, CheckCmdReq 262,
Avenger 427/502, GetAutoCmd 576, ValidateCmd 654-816, RedrawItemText 920,
SalveEffect 937, ValidateArrows 977; cmd.asm steal 83-209, salve 226,
throw 278, LoadStolenItemProp 1338, Cmd_01 1404; magic.asm 144-217 and the
$C7/$C8/$DD checks; attack.asm 195-216; timer_dur.asm 73; fight.asm
DecArrows 542; win.asm drops 64-118, copy back 651-670.

Btlgfx: btlgfx.asm UpdateObjPos 470, ShowMsg_02 2651, ValidateEquip 3033;
menu.asm GetMaxQty 289, UpdateEquipmentBuf 318, EquipItem 356-508,
DrawEquipItemText 1671, DrawInventoryItemText 1916, TextVar_03 2785;
cursor.asm 891-1036, 1110, 1155, 1410, 1462; cmd_anim.asm CmdAnim_16 166,
CmdAnim_01 1115; weapon.asm 399, 435, 1106-1160, 1596.

Ex (ours): menu_vwf.asm MenuVwfName / MenuVwfIconName, LongItemName (256);
btl_vwf.asm BtlSpanItem, Var type 3, BtlNamePrep, DrawRow, the name cache
key, BtlListEquip; fld_vwf.asm FldItemText; vwf.asm code $180
(ItemNamePtr, tools/gba_dlg.py).

Tables keyed by id: ItemName (256 x 9), ItemPrice (256), EquipProp (176 x
8), ItemProp (48 x 6, $B0-$DF), WeaponMagicHits (96), ItemMagicAnim (256),
WeaponAnimProp (144 x 4), ItemDescID (43), ItemEffect_tbl ($CE-$EA),
ItemStatusMaskTbl ($D5-$DC). Not keyed by id: ItemClasses, ElementStatus.

Bit-safe already (they move both bytes): treasure.asm 202/472, fat_choco
497, btlgfx menu.asm 486/519 and UpdateEquipmentBuf, CopyEquip,
init.asm 164, the 64-byte record copies, SwapInventoryByte.
