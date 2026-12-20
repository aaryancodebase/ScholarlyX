import {useEffect,useState} from 'react';
import {BookOpen,Users,Search,Quote,ArrowUpRight,Sparkles,Database} from 'lucide-react';
import {Link} from 'react-router-dom';
import {XAxis,YAxis,Tooltip,ResponsiveContainer,CartesianGrid,AreaChart,Area} from 'recharts';
import {getOverview,getHealth} from '../services/api';
import StatCard from '../components/StatCard';
import Topbar from '../components/Topbar';
export default function Overview(){
 const [data,setData]=useState(null),[health,setHealth]=useState(null),[error,setError]=useState('');
 useEffect(()=>{Promise.all([getOverview(),getHealth()]).then(([a,b])=>{setData(a);setHealth(b)}).catch(e=>setError(e.response?.data?.detail||'The research service is unavailable. Please try again shortly.'))},[]);
 return <><Topbar title="Overview" subtitle="A clear view of your academic research landscape."/>
 {!data&&!error&&<p role="status">Connecting to the research service. The first visit after inactivity may take a minute.</p>}
 {error&&<div className="alert error">{error}</div>}
 <section className="welcome-banner"><div><div className="welcome-kicker"><Sparkles size={14}/> RESEARCH INTELLIGENCE PLATFORM</div><h2>Find the signal in<br/><em>scientific literature.</em></h2><p>Search, compare and understand computer-science research with classical and semantic information retrieval.</p><Link className="primary-btn" to="/search">Explore research <ArrowUpRight size={16}/></Link></div><div className="banner-art"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="core-node"><BookOpen size={30}/></div><span className="node node-a">IR</span><span className="node node-b">NLP</span><span className="node node-c">AI</span></div></section>
 <div className="section-heading"><div><span className="eyebrow">YOUR DATASET</span><h2>Research at a glance</h2></div><span className={`connection ${health?.status==='healthy'?'good':''}`}><i/>{error?'Unavailable':health?.database||'Checking database'}</span></div>
 <div className="stats-grid"><StatCard label="Research papers" value={data?.total_papers?.toLocaleString()??'—'} detail="Indexed in your library" icon={BookOpen}/><StatCard label="Contributing authors" value={data?.total_authors?.toLocaleString()??'—'} detail="Unique author records" icon={Users} accent="violet"/><StatCard label="Search sessions" value={data?.total_searches?.toLocaleString()??'—'} detail="Queries recorded" icon={Search} accent="cyan"/><StatCard label="Average citations" value={data?Number(data.average_citations).toFixed(1):'—'} detail="Per indexed paper" icon={Quote} accent="amber"/></div>
 <div className="charts-grid"><section className="panel chart-panel"><div className="panel-head"><div><span className="eyebrow">PUBLICATION ACTIVITY</span><h3>Research output over time</h3></div><span className="subtle-pill">By year</span></div><div className="chart-wrap">{data?.yearly_publications?.length?<ResponsiveContainer width="100%" height="100%"><AreaChart data={data.yearly_publications}><defs><linearGradient id="pubFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#6d7cff" stopOpacity={.3}/><stop offset="100%" stopColor="#6d7cff" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#252c3b" vertical={false}/><XAxis dataKey="year" stroke="#68738a" tickLine={false} axisLine={false}/><YAxis stroke="#68738a" tickLine={false} axisLine={false}/><Tooltip contentStyle={{background:'#111827',border:'1px solid #2b3548',borderRadius:12}}/><Area type="monotone" dataKey="count" stroke="#8290ff" fill="url(#pubFill)" strokeWidth={2.5}/></AreaChart></ResponsiveContainer>:<div className="chart-empty"><Database size={22}/>Import papers to generate publication trends.</div>}</div></section>
 <section className="panel chart-panel"><div className="panel-head"><div><span className="eyebrow">RESEARCH AREAS</span><h3>Top subject categories</h3></div></div>
   {data?.top_categories?.length ? (
     <ol className="subject-bars" aria-label="Papers by subject">
       {data.top_categories.slice(0,7).map(({category,count}) => (
         <li key={category}>
           <span>{category}</span>
           <strong>{count.toLocaleString('en-US')}</strong>
           <div aria-hidden="true">
             <div style={{width: (100 * count / Math.max(1, data.top_categories[0].count)) + '%'}} />
           </div>
         </li>
       ))}
     </ol>
   ) : <div className="chart-wrap"><div className="chart-empty">Category distribution appears after dataset import.</div></div>}
 </section></div>
 <div className="bottom-cta"><div><div className="welcome-kicker"><Sparkles size={13}/> NEXT STEP</div><b>Ready to investigate a research question?</b><p>Run Boolean, TF-IDF, BM25, semantic or hybrid retrieval.</p></div><Link className="secondary-btn" to="/search">Open search <ArrowUpRight size={15}/></Link></div></>;
}
