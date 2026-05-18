import { useEffect, useMemo, useState } from "react"
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  Tooltip
} from "recharts"
const COLORS = {
  ink: "#0a0c10",
  ink2: "#111318",
  line: "#242c3e",
  mid: "#6b7fa0",
  txt: "#c8d4e8",
  bright: "#e8eef8",
  green: "#00e5a0",
  amber: "#ffaa00",
  blue: "#4fb3ff"
}
function fmtNum(value, digits = 1) {
  const n = Number(value)
  if (Number.isNaN(n)) return "--"
  return n.toFixed(digits)
}
function fmtInt(value) {
  const n = Number(value)
  if (Number.isNaN(n)) return "--"
  return Math.round(n).toString()
}
function fmtDate(value) {
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return "--"
  return d.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short"
  })
}
function App() {
  const [signals, setSignals] = useState([])
  const [history, setHistory] = useState([])
  const [selectedStock, setSelectedStock] = useState(null)
  const [spikeTab, setSpikeTab] = useState("fresh")
  const [searchTerm, setSearchTerm] = useState("")
  // LOAD JSON
  useEffect(() => {
    fetch("/signals.json")
      .then((res) => res.json())
      .then((data) => {
        const arr = Array.isArray(data) ? data : []
        setSignals(arr)
        if (arr.length > 0) {
          setSelectedStock(arr[0])
        }
      })
      .catch((err) => {
        console.error("signals load error", err)
        setSignals([])
      })
    fetch("/history.json")
      .then((res) => res.json())
      .then((data) => {
        setHistory(Array.isArray(data) ? data : [])
      })
      .catch((err) => {
        console.error("history load error", err)
        setHistory([])
      })
  }, [])
  // FILTERS
  const freshStocks = useMemo(() => {
    return signals.filter(
      (x) =>
        String(x.spike_type || "")
          .toUpperCase()
          .includes("FRESH")
    )
  }, [signals])
  const repeatStocks = useMemo(() => {
    return signals.filter(
      (x) =>
        String(x.spike_type || "")
          .toUpperCase()
          .includes("REPEAT")
    )
  }, [signals])
  const tabStocks = useMemo(() => {
    const source =
      spikeTab === "fresh"
        ? freshStocks
        : repeatStocks
    const q = searchTerm.toLowerCase()
    if (!q) return source
    return source.filter((s) =>
      String(s.symbol || "")
        .toLowerCase()
        .includes(q)
    )
  }, [
    freshStocks,
    repeatStocks,
    spikeTab,
    searchTerm
  ])
  // AUTO SELECT
  useEffect(() => {
    if (!selectedStock && tabStocks.length > 0) {
      setSelectedStock(tabStocks[0])
    }
  }, [tabStocks, selectedStock])
  // HISTORY
  const stockHistory = useMemo(() => {
    if (!selectedStock) return []
    return history.filter(
      (row) =>
        row.symbol === selectedStock.symbol
    )
  }, [history, selectedStock])
  // PERSISTENCE COUNT
const persistenceCount = useMemo(() => {

  return stockHistory.filter(
    (x) => Number(x.delivery_spike || 0) >= 1.5
  ).length

}, [stockHistory])

// FIRST SPIKE
const firstSpike = useMemo(() => {

  const spikes = stockHistory.filter(
    (x) => Number(x.delivery_spike || 0) >= 1.5
  )

  if (spikes.length === 0) return null

  return spikes[0]

}, [stockHistory])

// ENTRY RETURN
const entryReturn = useMemo(() => {

  if (!firstSpike) return null

  const firstPrice = Number(firstSpike.close || 0)
  const currentPrice = Number(selectedStock.close || 0)

  if (!firstPrice) return null

  return (
    ((currentPrice - firstPrice) / firstPrice) * 100
  )

}, [firstSpike, selectedStock])

// 52W POSITION
const position52W = useMemo(() => {

  if (!selectedStock) return "--"

  const raw =
    selectedStock.position_52w

  if (
    raw === undefined ||
    raw === null ||
    raw === ""
  ) {
    return "N/A"
  }

  const pos = Number(raw)

  if (Number.isNaN(pos)) {
    return "N/A"
  }

  if (pos >= 80) return "NEAR HIGH"
  if (pos >= 60) return "MID RANGE"

  return "WEAK"

}, [selectedStock])

  // CHART
  const chartData = useMemo(() => {
    return stockHistory.slice(-15).map((row) => ({
      date: fmtDate(row.date),
      spike: Number(row.delivery_spike || 0)
    }))
  }, [stockHistory])
  // LOADING
  if (!selectedStock) {
    return (
      <div className="min-h-screen bg-[#0a0c10] text-white p-10">
        Loading Radar...
      </div>
    )
  }
  return (
    <div className="min-h-screen bg-[#0a0c10] text-[#c8d4e8] flex">
      {/* LEFT PANEL */}
      <div className="w-[340px] border-r border-[#242c3e] bg-[#111318] flex flex-col">
        <div className="p-4 border-b border-[#242c3e]">
          <div className="text-[#00e5a0] font-bold text-xl mb-4">
            RADAR
          </div>
          {/* TABS */}
          <div className="flex mb-3 border border-[#242c3e] rounded overflow-hidden">
            <button
              onClick={() => setSpikeTab("fresh")}
              className={`flex-1 py-2 text-sm font-bold ${
                spikeTab === "fresh"
                  ? "bg-[#00e5a0] text-black"
                  : "bg-[#181d26] text-[#c8d4e8]"
              }`}
            >
              FRESH ({freshStocks.length})
            </button>
            <button
              onClick={() => setSpikeTab("repeat")}
              className={`flex-1 py-2 text-sm font-bold ${
                spikeTab === "repeat"
                  ? "bg-[#ffaa00] text-black"
                  : "bg-[#181d26] text-[#c8d4e8]"
              }`}
            >
              REPEAT ({repeatStocks.length})
            </button>
          </div>
          <input
            value={searchTerm}
            onChange={(e) =>
              setSearchTerm(e.target.value)
            }
            placeholder="Search symbol..."
            className="w-full bg-[#181d26] border border-[#242c3e] rounded px-3 py-2 text-sm outline-none"
          />
        </div>
        {/* STOCK LIST */}
        <div className="flex-1 overflow-y-auto">
          {tabStocks.map((stock) => {
            const isSelected =
              selectedStock.symbol === stock.symbol
            return (
              <button
                key={stock.symbol}
                onClick={() =>
                  setSelectedStock(stock)
                }
                className={`w-full p-4 border-b border-[#242c3e] text-left hover:bg-[#181d26] ${
                  isSelected
                    ? "bg-[#181d26]"
                    : ""
                }`}
              >
                <div className="flex justify-between">
                  <div>
                    <div className="font-bold text-white">
                      {stock.symbol}
                    </div>
                    <div className="text-xs text-[#6b7fa0] mt-1">
                      DEL {fmtInt(stock.delivery_pct)}%
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-[#00e5a0] font-bold">
                      {fmtNum(stock.delivery_spike)}x
                    </div>
                    <div className="text-xs text-[#6b7fa0]">
                      ₹{fmtNum(stock.close, 2)}
                    </div>
                  </div>
                </div>
              </button>
            )
          })}
        </div>
      </div>
      {/* MAIN PANEL */}
      <div className="flex-1 p-6 overflow-y-auto">
        {/* HEADER */}
        <div className="flex justify-between items-start mb-6">
          <div>
            <div className="text-5xl font-bold text-white">
              {selectedStock.symbol}
            </div>
            <div className="text-[#6b7fa0] mt-2">
              Delivery Radar Signal
            </div>
          </div>
          <div className="text-right">
            <div className="text-5xl font-bold text-white">
              ₹{fmtNum(selectedStock.close, 2)}
            </div>
            <div className="text-[#00e5a0] mt-2">
              {fmtNum(selectedStock.delivery_spike)}x
            </div>
          </div>
        </div>
        {/* METRICS */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="bg-[#111318] border border-[#242c3e] p-4 rounded">
            <div className="text-[#6b7fa0] text-sm">
              Delivery %
            </div>
            <div className="text-4xl text-white font-bold mt-2">
              {fmtInt(selectedStock.delivery_pct)}%
            </div>
          </div>
          <div className="bg-[#111318] border border-[#242c3e] p-4 rounded">
            <div className="text-[#6b7fa0] text-sm">
              Spike
            </div>
            <div className="text-4xl text-[#00e5a0] font-bold mt-2">
              {fmtNum(selectedStock.delivery_spike)}x
            </div>
          </div>
          <div className="bg-[#111318] border border-[#242c3e] p-4 rounded">
            <div className="text-[#6b7fa0] text-sm">
              DoD
            </div>
            <div className="text-4xl text-[#ffaa00] font-bold mt-2">
              {fmtNum(selectedStock.dod_turnover)}x
            </div>
          </div>
          <div className="bg-[#111318] border border-[#242c3e] p-4 rounded">
            <div className="text-[#6b7fa0] text-sm">
              Market Cap
            </div>
            <div className="text-4xl text-[#4fb3ff] font-bold mt-2">
              ₹{fmtInt(selectedStock.market_cap_cr)}Cr
            </div>
          </div>
        </div>
        {/* ENTRY CALCULATION */}
<div className="grid grid-cols-4 gap-4 mb-6">

  {/* PERSISTENCE */}
  <div className="bg-[#111318] border border-[#242c3e] rounded p-4">

    <div className="text-[#6b7fa0] text-sm mb-2">
      Persistence Count
    </div>

    <div className="text-4xl text-[#00e5a0] font-bold">
      {persistenceCount}
    </div>

    <div className="text-[#6b7fa0] text-xs mt-2">
      Total Spike Sessions
    </div>

  </div>

  {/* 52W POSITION */}
  <div className="bg-[#111318] border border-[#242c3e] rounded p-4">

    <div className="text-[#6b7fa0] text-sm mb-2">
      52W Position
    </div>

    <div
      className={`text-3xl font-bold ${
        position52W === "NEAR HIGH"
          ? "text-[#00e5a0]"
          : position52W === "MID RANGE"
          ? "text-[#ffaa00]"
          : "text-red-400"
      }`}
    >
      {position52W}
    </div>

    <div className="text-[#6b7fa0] text-xs mt-2">
      {selectedStock.position_52w
  ? `${fmtNum(selectedStock.position_52w, 1)}%`
  : "N/A"}
    </div>

  </div>

  {/* FIRST SPIKE */}
  <div className="bg-[#111318] border border-[#242c3e] rounded p-4">

    <div className="text-[#6b7fa0] text-sm mb-2">
      First Spike
    </div>

    <div className="text-3xl text-white font-bold">
      {firstSpike
        ? fmtDate(firstSpike.date)
        : "--"}
    </div>

    <div className="text-[#6b7fa0] text-xs mt-2">
      Entry Open
    </div>

  </div>

  {/* RETURN */}
  <div className="bg-[#111318] border border-[#242c3e] rounded p-4">

    <div className="text-[#6b7fa0] text-sm mb-2">
      Return Till Date
    </div>

    <div
      className={`text-4xl font-bold ${
        entryReturn >= 0
          ? "text-[#00e5a0]"
          : "text-red-400"
      }`}
    >
      {entryReturn
        ? `${fmtNum(entryReturn, 1)}%`
        : "N/A"}
    </div>

    <div className="text-[#6b7fa0] text-xs mt-2">
      Since First Spike
    </div>

  </div>

</div>
        {/* CHART */}
        <div className="bg-[#111318] border border-[#242c3e] rounded p-4">
          <div className="text-white font-bold mb-4">
            Delivery Spike Trend
          </div>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <XAxis
                  dataKey="date"
                  stroke="#6b7fa0"
                />
                <Tooltip />
                <Bar
  dataKey="spike"
  radius={[4, 4, 0, 0]}
>
  {chartData.map((entry, index) => (

    <Cell
      key={`cell-${index}`}
      fill={
        Number(entry.spike || 0) >= 1.5
          ? "#00e5a0"
          : "#3a455a"
      }
    />

  ))}
</Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        {/* SESSION HISTORY TABLE */}
<div className="mt-6 bg-[#111318] border border-[#242c3e] rounded p-4">
  <div className="flex items-center justify-between mb-4">
    <div className="text-white font-bold">
      Session History
    </div>
    <div className="text-[#6b7fa0] text-sm">
      Last {Math.min(stockHistory.length, 15)} Sessions
    </div>
  </div>
  <div className="overflow-x-auto">
    <table className="w-full border-collapse text-sm">
      <thead>
        <tr className="border-b border-[#242c3e] text-[#6b7fa0]">
          <th className="text-left py-3 px-2">DATE</th>
          <th className="text-left py-3 px-2">CLOSE</th>
          <th className="text-left py-3 px-2">CHG%</th>
          <th className="text-left py-3 px-2">DEL%</th>
          <th className="text-left py-3 px-2">SPIKE</th>
          <th className="text-left py-3 px-2">DoD</th>
          <th className="text-left py-3 px-2">DEL CR</th>
        </tr>
      </thead>
      <tbody>
        {stockHistory
          .slice(-15)
          .reverse()
          .map((row, idx) => {
            return (
              <tr
                key={idx}
                className="border-b border-[#181d26] hover:bg-[#181d26]"
              >
                <td className="py-3 px-2 text-white">
                  {fmtDate(row.date)}
                </td>
                <td className="py-3 px-2 text-white">
  ₹{fmtNum(row.close, 2)}
</td>

<td
  className={`py-3 px-2 font-bold ${
    Number(row.chg_pct || 0) >= 0
      ? "text-[#00e5a0]"
      : "text-red-400"
  }`}
>
  {Number(row.chg_pct || 0) >= 0 ? "+" : ""}
  {fmtNum(row.chg_pct, 1)}%
</td>

<td className="py-3 px-2 text-[#4fb3ff]">
  {fmtInt(row.delivery_pct)}%
</td>
                <td
  className={`py-3 px-2 font-bold ${
    Number(row.delivery_spike || 0) >= 1.5
      ? "text-[#00e5a0]"
      : "text-[#6b7fa0]"
  }`}
>
                  {fmtNum(row.delivery_spike, 1)}x
                </td>
                <td
  className={`py-3 px-2 font-bold ${
    Number(row.dod_turnover || 0) >= 2
      ? "text-[#ffaa00]"
      : "text-[#6b7fa0]"
  }`}
>
                  {fmtNum(row.dod_turnover, 1)}x
                </td>
                <td
  className={`py-3 px-2 font-bold ${
    Number(row.delivery_value_cr || 0) >= 5
      ? "text-white"
      : "text-[#6b7fa0]"
  }`}
>
                  ₹{fmtNum(row.delivery_value_cr, 1)}Cr
                </td>
              </tr>
            )
          })}
      </tbody>
    </table>
  </div>
</div>
      </div>
    </div>
  )
}
export default App