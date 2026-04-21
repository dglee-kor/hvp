import React, { useState, useEffect } from 'react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer 
} from 'recharts';
import { Settings, Thermometer, Droplets, Wind, Activity } from 'lucide-react';
import './App.css';
import SimulationDiagram from './components/SimulationDiagram';

const MAX_HISTORY = 50;

function App() {
  // State for control factors
  const [controls, setControls] = useState({
    staticPressure: 10,
    fanSpeed: 30,
    zoneTemperature: 24, // Setting Zone T
    measuredTemp: 15.3, // Actual Measured Zone T
    oaTemperature: 30, // Outdoor Air T
    humidity: 50,
    oaDamper: 40,
    raDamper: 80,
    saDamper: 100,
    valvePosition: 10,
    compressorSpeed: 65,
  });

  // State for chart history
  const [history, setHistory] = useState([]);

  // Handler for sliders
  const handleControlChange = (key, value) => {
    setControls(prev => ({
      ...prev,
      [key]: parseFloat(value)
    }));
  };

  // Simulation tick (updates history and derived sensors)
  useEffect(() => {
    const interval = setInterval(() => {
      setHistory(prev => {
        const newEntry = {
          time: new Date().toLocaleTimeString(),
          ...controls,
          // Add some fake jitter for realism
          staticPressureVar: controls.staticPressure + (Math.random() * 2 - 1),
          zoneTemperatureVar: controls.zoneTemperature + (Math.random() - 0.5),
          oaTemperatureVar: controls.oaTemperature + (Math.random() - 0.5),
          humidityVar: controls.humidity + (Math.random() - 0.5),
        };
        const nextHist = [...prev, newEntry];
        if (nextHist.length > MAX_HISTORY) return nextHist.slice(nextHist.length - MAX_HISTORY);
        return nextHist;
      });
    }, 1000);
    return () => clearInterval(interval);
  }, [controls]);

  return (
    <div id="app-container">
      {/* Left Control Panel */}
      <div className="left-panel panel">
        <div className="header">
          <h1>HVAC Simulator Control</h1>
          <Settings size={18} color="var(--accent-blue)" />
        </div>
        
        <div className="control-group">
          <ControlSlider label="Static Pressure" icon={<Activity size={16}/>} value={controls.staticPressure} min={0} max={100} onChange={v => handleControlChange('staticPressure', v)} />
          <ControlSlider label="Fan Speed" icon={<Wind size={16}/>} value={controls.fanSpeed} min={0} max={100} onChange={v => handleControlChange('fanSpeed', v)} />
          <ControlSlider label="Measured Zone Temp" icon={<Thermometer size={16} color="var(--accent-red)"/>} value={controls.measuredTemp} min={5} max={40} step={0.1} onChange={v => handleControlChange('measuredTemp', v)} />
          <ControlSlider label="Zone Set Temp" icon={<Thermometer size={16}/>} value={controls.zoneTemperature} min={10} max={40} step={0.5} onChange={v => handleControlChange('zoneTemperature', v)} />
          <ControlSlider label="OA Temperature" icon={<Thermometer size={16}/>} value={controls.oaTemperature} min={-10} max={45} step={0.5} onChange={v => handleControlChange('oaTemperature', v)} />
          <ControlSlider label="Humidity" icon={<Droplets size={16}/>} value={controls.humidity} min={0} max={100} onChange={v => handleControlChange('humidity', v)} />
          <ControlSlider label="OA Damper" icon={<Settings size={16}/>} value={controls.oaDamper} min={0} max={100} onChange={v => handleControlChange('oaDamper', v)} />
          <ControlSlider label="RA Damper" icon={<Settings size={16}/>} value={controls.raDamper} min={0} max={100} onChange={v => handleControlChange('raDamper', v)} />
          <ControlSlider label="SA Damper" icon={<Settings size={16}/>} value={controls.saDamper} min={0} max={100} onChange={v => handleControlChange('saDamper', v)} />
          <ControlSlider label="Valve Position" icon={<Settings size={16}/>} value={controls.valvePosition} min={0} max={100} onChange={v => handleControlChange('valvePosition', v)} />
          <ControlSlider label="Compressor Speed" icon={<Activity size={16}/>} value={controls.compressorSpeed} min={0} max={100} onChange={v => handleControlChange('compressorSpeed', v)} />
        </div>

        <div className="charts-container">
          <ChartWidget title="Zone Temperature Trend" data={history} dataKey="zoneTemperatureVar" color="var(--accent-red)" />
          <ChartWidget title="OA Temperature Trend" data={history} dataKey="oaTemperatureVar" color="var(--accent-orange)" />
          <ChartWidget title="Humidity Trend" data={history} dataKey="humidityVar" color="var(--accent-blue)" />
        </div>
      </div>

      {/* Main Simulation Visualization Panel */}
      <div className="main-panel panel">
        <SimulationDiagram controls={controls} />
      </div>
    </div>
  );
}

// Subcomponents
function ControlSlider({ label, value, min, max, step = 1, onChange, icon }) {
  return (
    <div className="control-item">
      <label>
        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>{icon} {label}</span>
        <span className="value-display">{value}</span>
      </label>
      <input 
        type="range" 
        value={value} 
        min={min} 
        max={max} 
        step={step} 
        onChange={(e) => onChange(e.target.value)} 
      />
    </div>
  );
}

function ChartWidget({ title, data, dataKey, color }) {
  return (
    <div className="chart-wrapper">
      <div className="chart-title">{title}</div>
      <ResponsiveContainer width="100%" height={100}>
        <LineChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2c3238" />
          <XAxis dataKey="time" hide />
          <YAxis stroke="#8b949e" fontSize={10} tickFormatter={(v) => v.toFixed(0)} />
          <Tooltip 
            contentStyle={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '4px', fontSize: '12px' }}
            itemStyle={{ color: '#c9d1d9' }}
            labelStyle={{ display: 'none' }}
          />
          <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default App;
