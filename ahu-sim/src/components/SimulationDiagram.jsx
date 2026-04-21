import React from 'react';

const SimulationDiagram = ({ controls }) => {
  // --- Simulation Logic (Fake Math for Visualization) ---
  
  // Calculate flow speeds based on fan speed and respective dampers
  // Using arbitrary constants to make the animation visible and reactive
  const baseFanSpd = Math.max(0.1, controls.fanSpeed);
  
  const oaFlow = (controls.oaDamper / 100) * (baseFanSpd / 100);
  const raFlow = (controls.raDamper / 100) * (baseFanSpd / 100);
  const saFlow = (controls.saDamper / 100) * (baseFanSpd / 100);
  
  // Convert flow to animation duration (lower duration = faster speed)
  const getDuration = (flowStr) => flowStr > 0.05 ? `${1.5 / flowStr}s` : '0s';
  const oaAnimDuration = getDuration(oaFlow);
  const raAnimDuration = getDuration(raFlow);
  const saAnimDuration = getDuration(saFlow);
  
  const fanAnimDuration = controls.fanSpeed > 0 ? `${100 / controls.fanSpeed}s` : '0s';
  const compressorRunning = controls.compressorSpeed > 0;
  const refrigerantAnimDuration = compressorRunning ? `${200 / controls.compressorSpeed}s` : '0s';

  // Calculate Mixed Air Temp
  const totalInDamper = controls.oaDamper + controls.raDamper;
  const oaRatio = totalInDamper > 0 ? (controls.oaDamper / totalInDamper) : 0;
  const mixedTemp = (controls.oaTemperature * oaRatio) + (controls.zoneTemperature * (1 - oaRatio));
  
  // ---------------- NEW REFRIGERANT PHYSICS ----------------
  const compSpeed = controls.compressorSpeed;
  const valvePos = controls.valvePosition;
  
  // High-Side Temp (Compressor Outlet to Exp Valve)
  // Compressors drastically heat up the gas based on RPM
  const highSideTemp = 25 + (compSpeed * 0.45) - (valvePos * 0.05);

  // Low-Side Temp (After Exp Valve to Evaporator Coil)
  // Inlet temp drops based on compressor speed, but warms slightly if valve is open too much.
  const refInletTemp = 15 - (compSpeed * 0.15) + (valvePos * 0.05);

  // Calculate Coil Cooling/Heating Effect (Air temp changes)
  const coolingEffect = (compSpeed / 100) * 12; // Max 12 deg drop
  const heatingEffect = (valvePos / 100) * 15; // Max 15 deg rise
  let saTemp = mixedTemp - coolingEffect + heatingEffect;
  if(controls.fanSpeed === 0 || controls.saDamper === 0) saTemp = controls.zoneTemperature; // If no air, stabilizes
  
  // Refrigerant Outlet Temp (picks up heat exchanged from air)
  const heatExchanged = Math.max(0, (mixedTemp - saTemp) * 0.5 * (controls.fanSpeed / 100));
  const refOutletTemp = refInletTemp + 5 + heatExchanged; // Return to chiller 
  // --------------------------------------------------------
  
  // Diagnostic Logic
  const getDiagnostic = () => {
    const error = controls.measuredTemp - saTemp;
    if (Math.abs(error) <= 2) return null; // Normal tolerance

    if (error > 2) {
      return {
        title: "⚠️ [경보] 토출 온도 이상 (과열)",
        desc: "예상 토출온도 대비 실측온도(Measured Temp)가 높습니다.",
        points: ["1) 칠러 압축기 효율 저하 및 냉매 부족상태 점검", "2) 외기(OA) 댐퍼 닫힘 불량 점검 (고온 외기 유입)", "3) 각 구역 배관 밸브 고착 확인"]
      };
    } else {
      return {
        title: "⚠️ [경보] 토출 온도 이상 (과냉)",
        desc: "예상 토출온도 대비 실측온도(Measured Temp)가 낮습니다.",
        points: ["1) 난방 밸브(Valve) 개방 불량 점검", "2) 외기(OA) 댐퍼 닫힘 불량 점검 (동절기 냉풍 유입)", "3) 토출구 온도 센서 교정 요망"]
      };
    }
  };
  const diagnostic = getDiagnostic();

  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div style={{ padding: '16px', borderBottom: '1px solid var(--panel-border)', backgroundColor: '#090c10' }}>
        <h2 style={{ margin: 0, fontSize: '1.2rem', color: '#fff', textAlign: 'center' }}>
          3-CHAMBER INLINE AHU SIMULATION
        </h2>
      </div>
      
      <div style={{ flex: 1, backgroundColor: '#090c10', overflow: 'hidden', position: 'relative' }}>
        <svg viewBox="0 0 1200 800" style={{ width: '100%', height: '100%' }}>
          <defs>
            <linearGradient id="duct-gradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#2c3a4d" />
              <stop offset="100%" stopColor="#1f2a36" />
            </linearGradient>
            <linearGradient id="hot-coil" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#802020" />
              <stop offset="50%" stopColor="#ff4500" />
              <stop offset="100%" stopColor="#802020" />
            </linearGradient>
            <linearGradient id="cool-coil" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#1a4d80" />
              <stop offset="50%" stopColor="#1e90ff" />
              <stop offset="100%" stopColor="#1a4d80" />
            </linearGradient>
            <linearGradient id="ahi-unit" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3b4453" />
              <stop offset="100%" stopColor="#252c36" />
            </linearGradient>
            <pattern id="filter-pattern" width="10" height="10" patternUnits="userSpaceOnUse">
              <path d="M 0,10 L 10,0 M 0,0 L 10,10" stroke="#777" strokeWidth="1" />
            </pattern>
          </defs>

          {/* Grid */}
          <g stroke="rgba(255,255,255,0.05)" strokeWidth="1">
            {Array.from({ length: 25 }).map((_, i) => (
              <line key={`v${i}`} x1={i * 50} y1="0" x2={i * 50} y2="800" />
            ))}
            {Array.from({ length: 17 }).map((_, i) => (
              <line key={`h${i}`} x1="0" y1={i * 50} x2="1200" y2={i * 50} />
            ))}
          </g>

          {/* ---------------- DUCTS (-150 dx shift applied) ---------------- */}
          {/* Return Air Duct (From Zone to RA port) */}
          <path d="M 1050 600 L 1050 700 L 100 700 L 100 350 L 200 350" fill="none" stroke="url(#duct-gradient)" strokeWidth="40" strokeLinejoin="round" />
          {/* Exhaust Air Duct */}
          <path d="M 300 350 L 300 200 L 50 200" fill="none" stroke="url(#duct-gradient)" strokeWidth="40" strokeLinejoin="round" />
          {/* Outdoor Air Duct */}
          <path d="M 390 150 L 390 350" fill="none" stroke="url(#duct-gradient)" strokeWidth="40" strokeLinejoin="round" />
          {/* Supply Air Duct (From SA port to Zone) */}
          <path d="M 750 420 L 1050 420 L 1050 500" fill="none" stroke="url(#duct-gradient)" strokeWidth="40" strokeLinejoin="round" />

          {/* ---------------- FLOW PARTICLES (ANIMATED) ---------------- */}
          {/* RA Flow */}
          <g style={raAnimDuration !== '0s' ? { animation: `flow-animation ${raAnimDuration} linear infinite` } : {}}>
             <path d="M 1050 600 L 1050 700 L 100 700 L 100 350 L 200 350" fill="none" stroke="var(--accent-blue)" strokeWidth="2" strokeDasharray="10 10" strokeLinecap="round" />
             <path d="M 300 400 L 300 200 L 50 200" fill="none" stroke="#666" strokeWidth="2" strokeDasharray="10 10" strokeLinecap="round" /> {/* EA assumes some exhaust if RA running */}
          </g>
          {/* OA Flow */}
          <g style={oaAnimDuration !== '0s' ? { animation: `flow-animation ${oaAnimDuration} linear infinite` } : {}}>
             <path d="M 390 150 L 390 360 L 450 420 L 550 420" fill="none" stroke="var(--accent-green)" strokeWidth="2" strokeDasharray="10 10" />
          </g>
          {/* SA Flow */}
          <g style={saAnimDuration !== '0s' ? { animation: `flow-animation ${saAnimDuration} linear infinite` } : {}}>
             <path d="M 700 420 L 1050 420 L 1050 500" fill="none" stroke="#fff" strokeWidth="2" strokeDasharray="10 10" />
          </g>


          {/* ---------------- AHU UNIT ---------------- */}
          {/* Chamber 1: RA/EA Section (x:150 -> 330) */}
          <rect x="150" y="350" width="180" height="150" fill="url(#ahi-unit)" stroke="var(--panel-border)" strokeWidth="3" />
          <text x="240" y="485" fill="#aaa" fontSize="12" textAnchor="middle">Chamber 1 (RA/EA)</text>
          
          <rect x="180" y="350" width="40" height="10" fill="#111" /> {/* RA Port */}
          <rect x="280" y="350" width="40" height="10" fill="#111" /> {/* EA Port */}
          <path d="M 330 400 L 330 450" fill="none" stroke="#666" strokeWidth="2" strokeDasharray="4 4" /> {/* Division */}

          {/* Chamber 2: OA/Coil Section (x:330 -> 590) */}
          <rect x="330" y="350" width="260" height="150" fill="url(#ahi-unit)" stroke="var(--panel-border)" strokeWidth="3" />
          <text x="460" y="485" fill="#aaa" fontSize="12" textAnchor="middle">Chamber 2 (OA/Coil)</text>
          
          <rect x="370" y="350" width="40" height="10" fill="#111" /> {/* OA Port */}

          {/* Chamber 3: SA Section (x:590 -> 750) */}
          <rect x="590" y="350" width="160" height="150" fill="url(#ahi-unit)" stroke="var(--panel-border)" strokeWidth="3" />
          <text x="670" y="485" fill="#aaa" fontSize="12" textAnchor="middle">Chamber 3 (SA)</text>
          
          <rect x="750" y="400" width="10" height="40" fill="#111" /> {/* SA Port */}


          {/* ---------------- INTERNAL COMPONENTS ---------------- */}
          
          {/* Return Fan (Inside Chamber 1) */}
          <g transform="translate(240, 420)">
            <path d="M -15 -35 Q 35 -35 35 15 Q 35 35 0 35 Q -35 35 -35 0 Q -35 -25 -15 -35 Z" fill="#445" stroke="#778" strokeWidth="2" />
            <g style={fanAnimDuration !== '0s' ? { animation: `fan-rotate ${fanAnimDuration} linear infinite`, transformOrigin: '0 0' } : {}}>
              <circle cx="0" cy="0" r="20" fill="#223" />
              {Array.from({ length: 6 }).map((_, i) => (
                <path key={i} d="M 0 0 L 0 -18" stroke="#abb" strokeWidth="2" transform={`rotate(${i * 60})`} />
              ))}
            </g>
            <circle cx="0" cy="0" r="4" fill="#fff" />
            <text x="0" y="55" fill="#fff" fontSize="12" textAnchor="middle">RA Fan</text>
          </g>

          {/* Filter, Coils (Inside Chamber 2) */}
          <rect x="430" y="360" width="15" height="130" fill="url(#filter-pattern)" stroke="#777" strokeWidth="2" />
          <text x="437" y="340" fill="#fff" fontSize="10" textAnchor="middle">Filter</text>

          <rect x="470" y="360" width="25" height="130" fill="url(#hot-coil)" stroke="#330000" strokeWidth="1" />
          <text x="482" y="340" fill="var(--accent-orange)" fontSize="10" textAnchor="middle">Heat</text>

          <rect x="520" y="360" width="40" height="130" fill="url(#cool-coil)" stroke="#001133" strokeWidth="1" />
          <path d="M 540 360 L 540 490" fill="none" stroke="#fff" strokeWidth="1" strokeDasharray="4 2" />
          <text x="540" y="340" fill="var(--accent-blue)" fontSize="10" textAnchor="middle">Cool</text>


          {/* Supply Fan (Inside Chamber 3) */}
          <g transform="translate(670, 420)">
            <path d="M -15 -45 Q 45 -45 45 15 Q 45 45 0 45 Q -45 45 -45 0 Q -45 -35 -15 -45 Z" fill="#445" stroke="#778" strokeWidth="2" />
            <g style={fanAnimDuration !== '0s' ? { animation: `fan-rotate ${fanAnimDuration} linear infinite`, transformOrigin: '0 0' } : {}}>
              <circle cx="0" cy="0" r="25" fill="#223" />
              {Array.from({ length: 6 }).map((_, i) => (
                <path key={i} d="M 0 0 L 0 -22" stroke="#abb" strokeWidth="3" transform={`rotate(${i * 60})`} />
              ))}
            </g>
            <circle cx="0" cy="0" r="5" fill="#fff" />
            <text x="0" y="65" fill="#fff" fontSize="12" textAnchor="middle">SA Fan</text>
          </g>

          
          {/* ---------------- DAMPERS ---------------- */}
          {/* RA Damper (Inside RA Duct) */}
          <g transform="translate(100, 420)">
            <rect x="-10" y="-30" width="20" height="60" fill="#333" stroke="var(--panel-border)" />
            <line x1="0" y1="-25" x2="0" y2="25" stroke="var(--accent-blue)" strokeWidth="3" transform={`rotate(${90 - (controls.raDamper * 0.9)})`} />
            <text x="-40" y="5" fill="#fff" fontSize="12">RA Damper ({controls.raDamper}%)</text>
          </g>

          {/* OA Damper (Inside OA Duct) */}
          <g transform="translate(390, 250)">
            <rect x="-30" y="-10" width="60" height="20" fill="#333" stroke="var(--panel-border)" />
            <line x1="-25" y1="0" x2="25" y2="0" stroke="var(--accent-green)" strokeWidth="3" transform={`rotate(${controls.oaDamper * 0.9})`} />
            <text x="40" y="5" fill="#fff" fontSize="12">OA Damper ({controls.oaDamper}%)</text>
          </g>

          {/* SA Damper (Inside SA Duct) */}
          <g transform="translate(790, 420)">
            <rect x="-10" y="-30" width="20" height="60" fill="#333" stroke="var(--panel-border)" />
            <line x1="0" y1="-25" x2="0" y2="25" stroke="#fff" strokeWidth="3" transform={`rotate(${controls.saDamper * 0.9})`} />
            <text x="25" y="-10" fill="#fff" fontSize="12">SA Damper ({controls.saDamper}%)</text>
          </g>


          {/* ---------------- CHILLER MODULE (TOP-RIGHT) ---------------- */}
          {/* Piping - Inlet (Cold, Blue) & Outlet (Warm, Teal) */}
          {/* Routing NO CROSSING: runs horizontally at y=300 and y=320 above the AHU, turns down to the coil (x:530, 550) */}
          <path d="M 940 180 L 940 300 L 530 300 L 530 360" fill="none" stroke="#001133" strokeWidth="6" strokeLinejoin="round" />
          <path d="M 550 360 L 550 320 L 980 320 L 980 180" fill="none" stroke="#003366" strokeWidth="6" strokeLinejoin="round" />
          
          <g style={refrigerantAnimDuration !== '0s' ? { animation: `flow-animation ${refrigerantAnimDuration} linear infinite reverse` } : {}}>
             <path d="M 940 180 L 940 300 L 530 300 L 530 360" fill="none" stroke="#4488ff" strokeWidth="2" strokeDasharray="8 8" strokeLinejoin="round" />
             <path d="M 550 360 L 550 320 L 980 320 L 980 180" fill="none" stroke="var(--accent-teal)" strokeWidth="2" strokeDasharray="8 8" strokeLinejoin="round" />
          </g>

          {/* Chiller Station Base */}
          <rect x="880" y="20" width="280" height="160" fill="rgba(20, 25, 35, 0.9)" stroke="var(--panel-border)" strokeWidth="2" rx="8" />
          <text x="1020" y="45" fill="#fff" fontSize="14" fontWeight="bold" textAnchor="middle">CHILLER MODULE</text>
          
          {/* Chiller Diagnostic Texts */}
          <text x="1020" y="70" fill="var(--accent-red)" fontSize="10" textAnchor="middle">고압 배관 온도(압축기~팽창밸브): {highSideTemp.toFixed(1)}°C</text>
          <text x="1020" y="85" fill="#4488ff" fontSize="10" textAnchor="middle">저압 배관 온도(팽창밸브 통과 후): {refInletTemp.toFixed(1)}°C</text>

          {/* 1. Compressor */}
          <g transform="translate(940, 110)">
            <circle cx="0" cy="0" r="30" fill="#111" stroke="#444" strokeWidth="2" />
            <g style={refrigerantAnimDuration !== '0s' ? { animation: `fan-rotate ${refrigerantAnimDuration} linear infinite`, transformOrigin: '0 0' } : {}}>
              <path d="M -18 0 L 18 0 M 0 -18 L 0 18" stroke="#fff" strokeWidth="4" />
            </g>
            <text x="0" y="45" fill="#ddd" fontSize="11" textAnchor="middle">Compressor</text>
          </g>

          {/* 2. Expansion Valve */}
          <g transform="translate(1020, 110)">
            <path d="M -15 -10 L -15 10 L 15 -10 L 15 10 Z" fill="#2c3e50" stroke="var(--accent-green)" strokeWidth="2" />
            <rect x="-4" y="-15" width="8" height="30" fill="#111" />
            <text x="0" y="45" fill="#ddd" fontSize="11" textAnchor="middle">Expansion Valve</text>
          </g>

          {/* 3. Condenser Fan (Exhaust) */}
          <g transform="translate(1100, 110)">
            <rect x="-20" y="-30" width="40" height="60" fill="#222" rx="4" />
            <g style={refrigerantAnimDuration !== '0s' ? { animation: `fan-rotate 1.5s linear infinite`, transformOrigin: '0 0' } : {}}>
              <path d="M -15 -15 L 15 15 M -15 15 L 15 -15" stroke="#aaa" strokeWidth="4" />
            </g>
            <text x="0" y="45" fill="#ddd" fontSize="11" textAnchor="middle">Condenser Fan</text>
          </g>


          {/* ---------------- ZONE 1 (VAV) ---------------- */}
          <g transform="translate(1010, 500)">
            <rect x="0" y="0" width="80" height="100" fill="#2c3e50" stroke="#fff" strokeWidth="2" />
            <text x="40" y="30" fill="#fff" fontSize="14" fontWeight="bold" textAnchor="middle">ZONE 1</text>
            <text x="40" y="55" fill="var(--accent-red)" fontSize="18" textAnchor="middle">{saTemp.toFixed(1)}°C</text>
            <text x="40" y="75" fill="var(--accent-blue)" fontSize="12" textAnchor="middle">{controls.humidity}% RH</text>
          </g>


          {/* ---------------- SENSORS ---------------- */}
          <SensorBox x="500" y="150" label="OA Sensor" value={`${controls.oaTemperature.toFixed(1)}°C`} color="var(--accent-green)" />
          <SensorBox x="300" y="270" label="Mixed Air Temp" value={`${mixedTemp.toFixed(1)}°C`} />
          <SensorBox x="530" y="550" label="SA 토출온도 (계산값)" value={`${saTemp.toFixed(1)}°C`} color="var(--accent-teal)" highlight />
          <SensorBox x="330" y="550" label="Supply Fan VFD" value={`${controls.fanSpeed}%`} color="var(--accent-green)" />

          {/* New Refrigerant Sensors */}
          <SensorBox x="600" y="270" label="Ref. Inlet Temp" value={`${refInletTemp.toFixed(1)}°C`} color="#4488ff" />
          <SensorBox x="820" y="340" label="Ref. Outlet Temp" value={`${refOutletTemp.toFixed(1)}°C`} color="var(--accent-orange)" />
        </svg>

        {/* Diagnostic Overlay */}
        {diagnostic && (
          <div style={{
            position: 'absolute',
            bottom: '20px',
            right: '20px',
            background: 'rgba(255, 30, 30, 0.15)',
            border: '2px solid var(--accent-red)',
            borderRadius: '8px',
            padding: '16px',
            color: '#fff',
            maxWidth: '350px',
            backdropFilter: 'blur(5px)',
            boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
            animation: 'pulse 2s infinite'
          }}>
            <h3 style={{ marginTop: 0, marginBottom: '8px', color: 'var(--accent-red)', fontSize: '1.1rem' }}>{diagnostic.title}</h3>
            <p style={{ margin: '0 0 12px 0', fontSize: '0.9rem', color: '#ccc' }}>{diagnostic.desc}</p>
            <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '0.85rem', color: '#ddd' }}>
              {diagnostic.points.map((pt, i) => <li key={i}>{pt}</li>)}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

// Helper SVG component for Sensor displays
const SensorBox = ({ x, y, label, value, color = "#fff", highlight = false }) => (
  <g transform={`translate(${x}, ${y})`}>
    <path d="M 0 0 L -20 20" stroke="#777" strokeWidth="1" strokeDasharray="3 3"/>
    <rect x="0" y="0" width="160" height="40" fill={highlight ? "rgba(30, 45, 60, 0.95)" : "rgba(15, 20, 30, 0.9)"} stroke={color} strokeWidth={highlight ? 2 : 1} rx="4" />
    <text x="10" y="16" fill="#aaa" fontSize="11">{label}</text>
    <text x="10" y="32" fill={color} fontSize="14" fontWeight="bold">{value}</text>
  </g>
);

export default SimulationDiagram;
