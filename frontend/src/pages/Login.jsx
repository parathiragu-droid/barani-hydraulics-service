import React, { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { Lock, User, Settings, ArrowLeft, ShieldCheck, Wrench, Cpu, Activity } from 'lucide-react';
import api from '../services/api';

const Login = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const loginType = searchParams.get('type');

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    
    try {
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', password);

      const res = await api.post('/auth/login', formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      });

      const { access_token, role } = res.data;

      if (loginType === 'admin' && role !== 'ADMIN') {
        setError('Access Denied: Admin credentials required.');
        return;
      }
      
      if (loginType === 'engineer' && role !== 'ENGINEER') {
        setError('Access Denied: Engineer credentials required.');
        return;
      }

      localStorage.setItem('token', access_token);
      localStorage.setItem('role', role);
      localStorage.setItem('username', username);

      if (role === 'ADMIN') {
        navigate('/admin');
      } else if (role === 'ENGINEER') {
        navigate('/engineer');
      }
    } catch (err) {
      setError('Invalid username or password');
    }
  };

  const autofillDemo = (user, pass) => {
    setUsername(user);
    setPassword(pass);
    setError('');
  };

  return (
    <div className="container-fluid p-0 min-vh-100 d-flex" style={{ backgroundColor: '#0f172a', fontFamily: "'Inter', sans-serif" }}>
      <div className="row g-0 w-100 min-vh-100">
        
        {/* Left Side: Industrial Brand Panel */}
        <div className="col-lg-6 d-none d-lg-flex flex-column justify-content-between p-5 position-relative overflow-hidden bg-tech-grid" style={{ backgroundColor: '#0b192c', borderRight: '1px solid #1e293b' }}>
          {/* Subtle Radial Glow */}
          <div style={{ position: 'absolute', top: '20%', left: '20%', width: '500px', height: '500px', background: 'radial-gradient(circle, rgba(2, 132, 199, 0.2) 0%, rgba(11, 25, 44, 0) 70%)', pointerEvents: 'none' }}></div>

          <div className="position-relative" style={{ zIndex: 2 }}>
            <Link to="/" className="d-inline-flex align-items-center gap-2 text-decoration-none mb-4">
              <ArrowLeft size={18} className="text-cyan" />
              <span className="text-muted small font-weight-semibold">Back to Public Portal</span>
            </Link>
            <div className="d-flex align-items-center gap-3 mb-3">
              <div className="p-3 rounded-12" style={{ backgroundColor: 'rgba(2, 132, 199, 0.2)', border: '1px solid rgba(56, 189, 248, 0.4)', color: '#38bdf8' }}>
                <Wrench size={32} />
              </div>
              <div>
                <h4 className="text-white font-weight-bold mb-0" style={{ letterSpacing: '-0.02em' }}>BARANI HYDRAULICS</h4>
                <span className="text-amber small font-weight-bold text-uppercase" style={{ letterSpacing: '1px', fontSize: '0.75rem' }}>India Private Limited</span>
              </div>
            </div>
          </div>

          <div className="position-relative my-auto py-5" style={{ zIndex: 2 }}>
            <div className="badge badge-status badge-new mb-3">⚡ Industrial Machinery Maintenance Platform</div>
            <h1 className="text-white font-weight-bold mb-3" style={{ fontSize: '2.5rem', lineHeight: '1.2' }}>
              Service Dispatch & Complaint Engine
            </h1>
            <p className="text-light lead mb-4" style={{ opacity: 0.85, fontSize: '1.05rem', maxWidth: '520px' }}>
              Enterprise field service portal for hydraulic machinery tracking, automated engineer dispatching, and SLA management.
            </p>

            {/* Industrial Stats Counter */}
            <div className="row g-3 mt-4" style={{ maxWidth: '540px' }}>
              <div className="col-4">
                <div className="p-3 rounded-12" style={{ backgroundColor: 'rgba(30, 41, 59, 0.8)', border: '1px solid #334155' }}>
                  <div className="text-cyan font-weight-bold h4 mb-0">1,500+</div>
                  <div className="text-muted text-xs text-uppercase font-weight-semibold">Active Machines</div>
                </div>
              </div>
              <div className="col-4">
                <div className="p-3 rounded-12" style={{ backgroundColor: 'rgba(30, 41, 59, 0.8)', border: '1px solid #334155' }}>
                  <div className="text-amber font-weight-bold h4 mb-0">99.4%</div>
                  <div className="text-muted text-xs text-uppercase font-weight-semibold">SLA Compliance</div>
                </div>
              </div>
              <div className="col-4">
                <div className="p-3 rounded-12" style={{ backgroundColor: 'rgba(30, 41, 59, 0.8)', border: '1px solid #334155' }}>
                  <div className="text-white font-weight-bold h4 mb-0">24×7</div>
                  <div className="text-muted text-xs text-uppercase font-weight-semibold">AI Assistant</div>
                </div>
              </div>
            </div>
          </div>

          <div className="position-relative text-muted small" style={{ zIndex: 2, fontSize: '0.8rem' }}>
            © 2026 Barani Hydraulics India Private Limited. All rights reserved.
          </div>
        </div>

        {/* Right Side: Enterprise Login Form */}
        <div className="col-lg-6 d-flex align-items-center justify-content-center p-4 p-md-5" style={{ background: 'radial-gradient(circle at 50% 0%, #ffffff 0%, #f8fafc 100%)' }}>
          <div className="w-100" style={{ maxWidth: '440px' }}>
            
            <div className="mb-4">
              <div className="d-inline-flex align-items-center justify-content-center p-2 mb-3 rounded-10" style={{ backgroundColor: '#f0f9ff', color: '#0284c7', border: '1px solid #bae6fd' }}>
                <Settings size={24} />
              </div>
              <h2 className="heading-dark font-weight-bold mb-1" style={{ fontSize: '1.75rem' }}>
                {loginType === 'admin' ? 'Executive Admin Access' : loginType === 'engineer' ? 'Field Engineer Portal' : 'Enterprise Portal Sign In'}
              </h2>
              <p className="text-secondary small mb-0">Authenticate with your BHIPL corporate credentials</p>
            </div>

            {error && (
              <div className="alert alert-danger py-2 px-3 border-0 mb-4" style={{ backgroundColor: '#fef2f2', color: '#dc2626', border: '1px solid #fecaca', borderRadius: '10px', fontSize: '0.875rem' }}>
                {error}
              </div>
            )}

            <form onSubmit={handleLogin}>
              <div className="form-group mb-3">
                <label className="small font-weight-bold text-uppercase text-secondary mb-2" style={{ letterSpacing: '0.5px', fontSize: '0.75rem' }}>Corporate Username</label>
                <div className="input-group">
                  <span className="input-group-text border-0" style={{ backgroundColor: '#f8fafc', color: '#0284c7', borderTopLeftRadius: '10px', borderBottomLeftRadius: '10px', paddingLeft: '14px', border: '1.5px solid #cbd5e1', borderRight: 'none' }}>
                    <User size={18} />
                  </span>
                  <input 
                    type="text" 
                    className="form-control form-control-obsidian" 
                    style={{ borderTopLeftRadius: 0, borderBottomLeftRadius: 0, borderLeft: 'none' }}
                    value={username} 
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="e.g. admin or arun..."
                    required 
                  />
                </div>
              </div>

              <div className="form-group mb-4">
                <label className="small font-weight-bold text-uppercase text-secondary mb-2" style={{ letterSpacing: '0.5px', fontSize: '0.75rem' }}>Account Password</label>
                <div className="input-group">
                  <span className="input-group-text border-0" style={{ backgroundColor: '#f8fafc', color: '#0284c7', borderTopLeftRadius: '10px', borderBottomLeftRadius: '10px', paddingLeft: '14px', border: '1.5px solid #cbd5e1', borderRight: 'none' }}>
                    <Lock size={18} />
                  </span>
                  <input 
                    type="password" 
                    className="form-control form-control-obsidian" 
                    style={{ borderTopLeftRadius: 0, borderBottomLeftRadius: 0, borderLeft: 'none' }}
                    value={password} 
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password..."
                    required 
                  />
                </div>
              </div>

              <button 
                type="submit" 
                className="btn btn-obsidian-primary w-100 py-3 mb-4 font-weight-bold"
                style={{ fontSize: '0.975rem' }}
              >
                Authenticate & Enter Portal
              </button>

              <div className="text-center d-lg-none mb-4">
                <Link to="/" style={{ color: '#64748b', textDecoration: 'none', fontSize: '0.875rem' }} className="d-inline-flex align-items-center gap-1">
                  <ArrowLeft size={16} />
                  <span>Return to Public Website</span>
                </Link>
              </div>
            </form>

            <div className="mt-4 pt-3 text-center small" style={{ borderTop: '1px solid #e2e8f0' }}>
              <p className="mb-2 font-weight-bold text-secondary text-xs text-uppercase" style={{ letterSpacing: '0.5px' }}>Quick Demo Credentials:</p>
              <div className="d-flex justify-content-center gap-2 flex-wrap">
                <button 
                  type="button"
                  onClick={() => autofillDemo('admin', 'admin123')}
                  className="btn btn-obsidian-outline btn-sm py-1 px-3"
                  style={{ fontSize: '0.775rem' }}
                >
                  🛡️ Admin: admin / admin123
                </button>
                <button 
                  type="button"
                  onClick={() => autofillDemo('arun', '123')}
                  className="btn btn-obsidian-outline btn-sm py-1 px-3"
                  style={{ fontSize: '0.775rem' }}
                >
                  🔧 Engineer: arun / 123
                </button>
              </div>
            </div>

          </div>
        </div>

      </div>
    </div>
  );
};

export default Login;
