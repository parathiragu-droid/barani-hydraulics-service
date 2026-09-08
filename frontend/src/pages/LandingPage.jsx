import React from 'react';
import { Link } from 'react-router-dom';
import { Settings, Wrench, Clock, ShieldCheck, MapPin, Search, Cpu, Activity, ArrowRight } from 'lucide-react';
import './LandingPage.css';

const LandingPage = () => {
  return (
    <div className="landing-container">
      {/* Top Professional Header */}
      <nav className="navbar navbar-expand-lg obsidian-navbar sticky-top">
        <div className="container">
          <Link className="navbar-brand d-flex align-items-center gap-3" to="/">
            <div className="brand-icon-box">
              <Settings size={22} className="spin-hover" />
            </div>
            <div className="brand-text-container">
              <span className="brand-title">BARANI HYDRAULICS</span>
              <span className="brand-subtitle d-block">SERVICE & SUPPORT PORTAL</span>
            </div>
          </Link>

          <div className="collapse navbar-collapse justify-content-end">
            <ul className="navbar-nav align-items-center gap-2">
              <li className="nav-item"><Link className="nav-link active-link" to="/">Home</Link></li>
              <li className="nav-item"><Link className="nav-link" to="/support">Customer Portal</Link></li>
              <li className="nav-item"><Link className="nav-link" to="/support">Track Complaint</Link></li>
              <li className="nav-item ml-2">
                <Link className="btn btn-portal-outline btn-sm" to="/login?type=engineer">Engineer Login</Link>
              </li>
              <li className="nav-item">
                <Link className="btn btn-portal-primary btn-sm" to="/login?type=admin">Admin Login</Link>
              </li>
            </ul>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <header className="hero-section text-center position-relative">
        <div className="container hero-content position-relative z-1">
          <div className="badge-pill mb-4 d-inline-flex align-items-center">
            <Activity size={14} className="text-aqua mr-2" />
            <span className="small text-uppercase font-weight-bold">Industrial Grade Service Platform</span>
          </div>
          <h1 className="hero-title">Precision Hydraulic Service & Smart Support Portal</h1>
          <p className="hero-subtitle">
            Automated complaint registration, intelligent engineer dispatching, and real-time machine service tracking engineered for maximum uptime.
          </p>
          <div className="d-flex justify-content-center gap-3 mt-4 flex-wrap">
            <Link to="/support" className="btn btn-hero-aqua d-flex align-items-center gap-2">
              <span>Register Service Request</span>
              <ArrowRight size={18} />
            </Link>
            <Link to="/support" className="btn btn-hero-outline d-flex align-items-center gap-2">
              <Search size={18} />
              <span>Track Complaint Status</span>
            </Link>
          </div>

          {/* Quick Metrics Bar */}
          <div className="hero-metrics-grid mt-5">
            <div className="metric-box">
              <div className="metric-num">99.4%</div>
              <div className="metric-label">Service SLA Rate</div>
            </div>
            <div className="metric-divider"></div>
            <div className="metric-box">
              <div className="metric-num">&lt; 15m</div>
              <div className="metric-label">Smart Dispatch Time</div>
            </div>
            <div className="metric-divider"></div>
            <div className="metric-box">
              <div className="metric-num">24 / 7</div>
              <div className="metric-label">Automated Support</div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Features Grid */}
      <section className="features-section">
        <div className="container">
          <div className="text-center mb-5">
            <h2 className="section-title">Enterprise Service Architecture</h2>
            <p className="section-subtitle">Designed specifically for industrial hydraulic press maintenance and rapid response.</p>
          </div>
          
          <div className="row g-4">
            <FeatureCard 
              icon={<Clock size={28} />} 
              title="24×7 Instant Portal" 
              desc="Register hydraulic machinery issues anytime via interactive AI diagnostic assistant." 
            />
            <FeatureCard 
              icon={<Cpu size={28} />} 
              title="Smart AI Dispatch" 
              desc="Instant ticket generation with automated skill and location matching." 
            />
            <FeatureCard 
              icon={<MapPin size={28} />} 
              title="Engineer Routing" 
              desc="Automatic routing to specialized field engineers based on district proximity." 
            />
            <FeatureCard 
              icon={<Search size={28} />} 
              title="Live Ticket Tracking" 
              desc="Track complaint resolution stages from scheduled visit to work completion." 
            />
            <FeatureCard 
              icon={<ShieldCheck size={28} />} 
              title="Service History" 
              desc="Maintain complete audit history and digital logs for all machine serial numbers." 
            />
            <FeatureCard 
              icon={<Wrench size={28} />} 
              title="Quality Feedback" 
              desc="Rating system and customer feedback for service satisfaction guarantee." 
            />
          </div>
        </div>
      </section>

      {/* Trust Banner */}
      <section className="banner-section">
        <div className="container">
          <div className="banner-card">
            <div className="row align-items-center">
              <div className="col-lg-8">
                <h3 className="text-white mb-2 font-weight-bold">Need Immediate Technical Assistance?</h3>
                <p className="text-light mb-0" style={{ opacity: 0.9 }}>Our support portal is ready to process your machine complaint and dispatch engineers immediately.</p>
              </div>
              <div className="col-lg-4 text-lg-end mt-3 mt-lg-0">
                <Link to="/support" className="btn btn-banner-action px-4">Open Support Portal</Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="obsidian-footer text-center">
        <div className="container">
          <div className="d-flex justify-content-between align-items-center flex-wrap gap-3">
            <div className="d-flex align-items-center">
              <Settings size={18} className="text-aqua mr-2" />
              <span className="font-weight-bold text-white">Barani Hydraulics</span>
              <span className="text-light ml-2" style={{ opacity: 0.7 }}>© 2026 All Rights Reserved.</span>
            </div>
            <div className="d-flex align-items-center gap-2">
              <span className="status-dot"></span>
              <small className="text-light font-weight-bold">SYSTEM ONLINE</small>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

const FeatureCard = ({ icon, title, desc }) => (
  <div className="col-md-4">
    <div className="feature-card h-100 p-4">
      <div className="feature-icon-wrapper mb-3">
        {icon}
      </div>
      <h5 className="card-title heading-dark font-weight-bold mb-2">{title}</h5>
      <p className="card-text text-secondary mb-0">{desc}</p>
    </div>
  </div>
);

export default LandingPage;
