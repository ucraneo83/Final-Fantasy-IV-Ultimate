-- Mesen, driven from Python (test/mesen_core.py) over two named pipes: at the end of a frame it waits for commands
-- until one says "run". After Chrono Trigger Ultimate's tests/mesen_bridge.lua.
-- run N MASK | w/s/v OFF LEN + bytes (work, save, video ram) | W | S | V (read all of it) | p (picture, PNG)
-- | save | load LEN + bytes | reset | quit
local T = emu.memType
local MEM = { w = T.snesWorkRam, s = T.snesSaveRam, v = T.snesVideoRam }
local cmd, out, left, mask, want, hook
local KEYS = { [0] = "b", "y", "select", "start", "up", "down", "left", "right", "a", "x", "l", "r" }

emu.addEventCallback(function()
  local inp = {}
  for i = 0, 11 do inp[KEYS[i]] = (mask or 0) >> i & 1 == 1 end
  emu.setInput(inp, 0)
end, emu.eventType.inputPolled)

local function dump(kind)
  local size = emu.getMemorySize(kind)
  local t, F, v = { string.pack("<I4", size) }, "<" .. string.rep("I4", 64), {}
  for a = 0, size - 1, 256 do
    for i = 0, 63 do v[i + 1] = emu.read32(a + 4 * i, kind, false) end
    t[#t + 1] = string.pack(F, table.unpack(v, 1, 64))
  end
  out:write(table.concat(t))
end

local function put(kind, off, len)
  local d = cmd:read(len)
  for i = 1, len do emu.write(off + i - 1, d:byte(i), kind) end
end

local function blob(d) out:write(string.pack("<I4", #d)); out:write(d) end

-- inside: this is an exec callback, the only place where Mesen lets a script save and load states
local function serve(inside)
  while true do
    out:flush()
    if not want then
      local l = cmd:read("l")
      if not l then emu.stop(0); left = 1 << 40; return end
      want = {}
      for x in l:gmatch("%S+") do want[#want + 1] = x end
    end
    local c, a, b = want[1], tonumber(want[2]), tonumber(want[3])
    if (c == "save" or c == "load") and not inside then return end       -- goes on in the exec callback
    want = nil
    if c == "run" then left, mask = a, b; return
    elseif MEM[c] then put(MEM[c], a, b)
    elseif MEM[c:lower()] then dump(MEM[c:lower()])
    elseif c == "p" then blob(emu.takeScreenshot())
    elseif c == "save" then blob(emu.createSavestate())
    elseif c == "load" then out:write(emu.loadSavestate(cmd:read(a)) and "1" or "0")
    elseif c == "reset" then emu.reset(); left = 1; return
    elseif c == "quit" then emu.stop(0); left = 1 << 40; return
    end
  end
end

local function off()
  if hook then emu.removeMemoryCallback(hook, emu.callbackType.exec, 0, 0xFFFFFF, emu.cpuType.snes, T.snesMemory); hook = nil end
end

emu.addEventCallback(function()
  off()
  if not cmd then
    cmd = io.open(os.getenv("BRIDGE") .. "/cmd", "rb"); out = io.open(os.getenv("BRIDGE") .. "/out", "wb"); left = 1
  end
  left = left - 1
  if left > 0 then return end
  serve(false)
  if want then
    hook = emu.addMemoryCallback(function() if want then serve(true) end end, emu.callbackType.exec, 0, 0xFFFFFF, emu.cpuType.snes, T.snesMemory)
  end
end, emu.eventType.endFrame)
