import React, {useEffect} from 'react';
import {NavLink,Routes,Route,useLocation} from 'react-router-dom';
import {Home,Analyze,Research,Models,About,HLink} from './upstream.jsx';
import {ShieldAlert} from 'lucide-react';
import './skin.css';

const tabs=[['/skin','Home',true],['/skin/analyze','Analyze'],['/skin/research','Research'],['/skin/models','Models'],['/skin/about','About']];
export default function SkinApp(){
  const {pathname}=useLocation();
  useEffect(()=>{window.scrollTo(0,0)},[pathname]);
  return <div className="skin-app">
    <div className="skin-tabs"><div className="skin-tabs-inner"><span className="skin-title">Skin Lesion Analysis <small>TrustSkin-AI · HAM10000</small></span><nav aria-label="Skin analysis navigation">{tabs.map(([to,label,end])=><NavLink key={to} to={to} end={!!end}>{label}</NavLink>)}</nav></div></div>
    <div className="disclaimer"><ShieldAlert size={14}/> Research prototype. Not intended for medical diagnosis.</div>
    <div className="skin-main" id="skin-main">
      <Routes>
        <Route index element={<Home/>}/>
        <Route path="analyze" element={<Analyze/>}/>
        <Route path="research" element={<Research/>}/>
        <Route path="models" element={<Models/>}/>
        <Route path="about" element={<About/>}/>
        <Route path="*" element={<><h1>Page not found</h1><HLink href="#home">Return home</HLink></>}/>
      </Routes>
    </div>
  </div>
}
