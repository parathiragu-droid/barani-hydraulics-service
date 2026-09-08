import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  LogOut, LayoutDashboard, Users, Wrench, FileText, Settings, Plus, 
  Activity, CheckCircle, Clock, ShieldAlert, Cpu, Camera, Sparkles, Eye, ExternalLink 
} from 'lucide-react';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, ArcElement } from 'chart.js';
import api from '../services/api';
import { formatAddress } from '../utils/addressFormatter';
import './AdminDashboard.css';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, ArcElement);

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [engineers, setEngineers] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [machines, setMachines] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [imagePreviewModal, setImagePreviewModal] = useState(null);

  
  const [reassignModalOpen, setReassignModalOpen] = useState(false);
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [selectedEngineer, setSelectedEngineer] = useState('');
  
  const [customerModalOpen, setCustomerModalOpen] = useState(false);
  const [newCustomer, setNewCustomer] = useState({ name: '', company_name: '', phone: '', city: '', state: '' });

  const [machineModalOpen, setMachineModalOpen] = useState(false);
  const [newMachine, setNewMachine] = useState({ serial_number: '', model: '', customer_id: '' });

  const [engineerModalOpen, setEngineerModalOpen] = useState(false);
  const [newEngineer, setNewEngineer] = useState({ name: '', department_id: '', specialization: '', phone: '', email: '', location: 'Chennai' });

  const navigate = useNavigate();

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const statsRes = await api.get('/admin/dashboard-stats');
      setStats(statsRes.data);
    } catch (err) {
      console.error('Error fetching dashboard stats:', err);
    }

    try {
      const compRes = await api.get('/admin/complaints');
      setComplaints(compRes.data);
    } catch (err) {
      console.error('Error fetching complaints:', err);
    }

    try {
      const engRes = await api.get('/admin/engineers');
      setEngineers(engRes.data);
    } catch (err) {
      console.error('Error fetching engineers:', err);
    }

    try {
      const custRes = await api.get('/admin/customers');
      setCustomers(custRes.data);
    } catch (err) {
      console.error('Error fetching customers:', err);
    }

    try {
      const machRes = await api.get('/admin/machines');
      setMachines(machRes.data);
    } catch (err) {
      console.error('Error fetching machines:', err);
    }

    try {
      const deptRes = await api.get('/admin/departments');
      setDepartments(deptRes.data);
    } catch (err) {
      console.error('Error fetching departments:', err);
    }
  };

  const handleReassign = async () => {
    try {
      await api.post(`/admin/complaints/${selectedComplaint}/reassign`, { engineer_id: selectedEngineer });
      setReassignModalOpen(false);
      fetchDashboardData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to reassign engineer');
    }
  };

  const handleDeleteComplaint = async (complaintId) => {
    if (window.confirm('Are you sure you want to delete this complaint?')) {
      try {
        await api.delete(`/admin/complaints/${complaintId}`);
        fetchDashboardData();
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to delete complaint');
      }
    }
  };

  const handleDeleteCustomer = async (customerId) => {
    if (window.confirm('Are you sure you want to delete this customer? This will also delete all their machines and complaints.')) {
      try {
        await api.delete(`/admin/customers/${customerId}`);
        fetchDashboardData();
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to delete customer');
      }
    }
  };

  const handleDeleteMachine = async (machineId) => {
    if (window.confirm('Are you sure you want to delete this machine? This will also delete all complaints associated with it.')) {
      try {
        await api.delete(`/admin/machines/${machineId}`);
        fetchDashboardData();
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to delete machine');
      }
    }
  };

  const handleAddCustomer = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/customers', newCustomer);
      setCustomerModalOpen(false);
      setNewCustomer({ name: '', company_name: '', phone: '', city: '', state: '' });
      fetchDashboardData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add customer');
    }
  };

  const handleAddMachine = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/machines', newMachine);
      setMachineModalOpen(false);
      setNewMachine({ serial_number: '', model: '', customer_id: '' });
      fetchDashboardData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add machine');
    }
  };

  const handleAddEngineer = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/admin/engineers', newEngineer);
      setEngineerModalOpen(false);
      setNewEngineer({ name: '', department_id: '', specialization: '', phone: '', email: '', location: 'Chennai' });
      fetchDashboardData();
      alert(`Engineer account created successfully!\n\nUsername: ${res.data.username}`);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add engineer');
    }
  };

  const handleLogout = () => {
    localStorage.clear();
    navigate('/login');
  };

  const barChartData = {
    labels: ['New/Assigned', 'Accepted', 'Scheduled', 'In Progress', 'Completed', 'Closed'],
    datasets: [
      {
        label: 'Complaints Breakdown',
        data: stats ? [stats.new_complaints, stats.accepted_complaints, stats.visit_scheduled, stats.in_progress, stats.completed, stats.closed] : [],
        backgroundColor: ['#0284c7', '#6366f1', '#d97706', '#ea580c', '#16a34a', '#475569'],
        borderRadius: 8
      }
    ]
  };

  return (
    <div className="admin-layout">
      
      {/* Categorized Sidebar Navigation */}
      <aside className="admin-sidebar">
        <div className="sidebar-brand-box d-flex align-items-center gap-3">
          <div className="p-2 rounded-10" style={{ backgroundColor: 'rgba(2, 132, 199, 0.2)', border: '1px solid rgba(56, 189, 248, 0.4)', color: '#38bdf8' }}>
            <Settings size={20} />
          </div>
          <div>
            <span className="text-white font-weight-bold d-block" style={{ fontSize: '0.95rem', letterSpacing: '-0.01em' }}>BARANI HYDRAULICS</span>
            <span className="text-amber font-weight-bold text-uppercase" style={{ fontSize: '0.65rem', letterSpacing: '0.5px' }}>EXECUTIVE DASHBOARD</span>
          </div>
        </div>

        <nav className="my-2">
          <div className="nav-section-label">Overview</div>
          <button className={`sidebar-nav-item ${activeTab === 'dashboard' ? 'active' : ''}`} onClick={() => setActiveTab('dashboard')}>
            <LayoutDashboard size={18} />
            <span>Control Center</span>
          </button>

          <div className="nav-section-label">Service Management</div>
          <button className={`sidebar-nav-item ${activeTab === 'complaints' ? 'active' : ''}`} onClick={() => setActiveTab('complaints')}>
            <FileText size={18} />
            <span>Complaints & Tickets</span>
          </button>
          <button className={`sidebar-nav-item ${activeTab === 'engineers' ? 'active' : ''}`} onClick={() => setActiveTab('engineers')}>
            <Wrench size={18} />
            <span>Field Engineers</span>
          </button>

          <div className="nav-section-label">System Directory</div>
          <button className={`sidebar-nav-item ${activeTab === 'customers' ? 'active' : ''}`} onClick={() => setActiveTab('customers')}>
            <Users size={18} />
            <span>Customer Accounts</span>
          </button>
          <button className={`sidebar-nav-item ${activeTab === 'machines' ? 'active' : ''}`} onClick={() => setActiveTab('machines')}>
            <Cpu size={18} />
            <span>Machine Registry</span>
          </button>
        </nav>

        <div className="sidebar-user-box">
          <button onClick={handleLogout} className="btn btn-obsidian-danger w-100 justify-content-center">
            <LogOut size={16} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="admin-main">
        
        {/* Top Operational Header */}
        <header className="admin-topbar">
          <div>
            <h4 className="heading-dark font-weight-bold mb-0">System Operations Control</h4>
            <small className="text-secondary">Barani Hydraulics India Private Limited • Service Portal</small>
          </div>
          <div className="d-flex align-items-center gap-3">
            <div className="badge badge-status badge-completed">
              <Activity size={12} /> System Status: Operational
            </div>
          </div>
        </header>

        <div className="p-4 p-md-5">
          
          {/* TAB 1: EXECUTIVE CONTROL CENTER */}
          {activeTab === 'dashboard' && stats && (
            <div className="animate-entrance">
              
              {/* Asymmetric Metric Blocks */}
              <div className="row g-4 mb-4">
                
                {/* Hero Metric Block 1 */}
                <div className="col-lg-6 col-xl-3">
                  <div className="hero-metric-tile h-100">
                    <div className="d-flex align-items-center justify-content-between mb-3">
                      <span className="text-secondary text-xs text-uppercase font-weight-bold" style={{ letterSpacing: '0.5px' }}>Total Complaints</span>
                      <div className="p-2 rounded-8" style={{ backgroundColor: '#f0f9ff', color: '#0284c7' }}>
                        <FileText size={18} />
                      </div>
                    </div>
                    <div className="heading-dark font-weight-bold h1 mb-1" style={{ fontSize: '2.5rem' }}>{stats.total_complaints}</div>
                    <span className="badge badge-status badge-new">Active Lifecycle Records</span>
                  </div>
                </div>

                {/* Hero Metric Block 2 */}
                <div className="col-lg-6 col-xl-3">
                  <div className="hero-metric-tile h-100">
                    <div className="d-flex align-items-center justify-content-between mb-3">
                      <span className="text-secondary text-xs text-uppercase font-weight-bold" style={{ letterSpacing: '0.5px' }}>Registered Clients</span>
                      <div className="p-2 rounded-8" style={{ backgroundColor: '#f0fdf4', color: '#16a34a' }}>
                        <Users size={18} />
                      </div>
                    </div>
                    <div className="heading-dark font-weight-bold h1 mb-1" style={{ fontSize: '2.5rem' }}>{stats.total_customers}</div>
                    <span className="badge badge-status badge-completed">Verified Enterprise Clients</span>
                  </div>
                </div>

                {/* Compact Horizontal Stat Strip 1 & 2 */}
                <div className="col-lg-12 col-xl-6">
                  <div className="d-flex flex-column gap-3 h-100">
                    <div className="compact-stat-strip flex-grow-1">
                      <div className="d-flex align-items-center gap-3">
                        <div className="p-3 rounded-12" style={{ backgroundColor: '#fef3c7', color: '#d97706' }}>
                          <Cpu size={22} />
                        </div>
                        <div>
                          <div className="text-secondary text-xs text-uppercase font-weight-bold">Registered Hydraulics Fleet</div>
                          <div className="heading-dark font-weight-bold h4 mb-0">{stats.total_machines} Installed Machines</div>
                        </div>
                      </div>
                      <button className="btn btn-obsidian-ghost btn-sm" onClick={() => setActiveTab('machines')}>Registry →</button>
                    </div>

                    <div className="compact-stat-strip flex-grow-1">
                      <div className="d-flex align-items-center gap-3">
                        <div className="p-3 rounded-12" style={{ backgroundColor: '#e0e7ff', color: '#4338ca' }}>
                          <Wrench size={22} />
                        </div>
                        <div>
                          <div className="text-secondary text-xs text-uppercase font-weight-bold">Field Specialist Force</div>
                          <div className="heading-dark font-weight-bold h4 mb-0">{stats.available_engineers} Engineers Available</div>
                        </div>
                      </div>
                      <button className="btn btn-obsidian-ghost btn-sm" onClick={() => setActiveTab('engineers')}>Directory →</button>
                    </div>
                  </div>
                </div>

              </div>

              {/* Status Distribution Progress Rail */}
              <div className="status-distribution-container">
                <div className="d-flex align-items-center justify-content-between">
                  <h6 className="heading-dark font-weight-bold mb-0">Complaint Lifecycle Distribution</h6>
                  <span className="small text-secondary font-weight-semibold">Live Operational Flow</span>
                </div>

                <div className="status-progress-track">
                  <div className="status-progress-segment" style={{ width: `${(stats.new_complaints / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#0284c7' }} title="New / Auto-Assigned" />
                  <div className="status-progress-segment" style={{ width: `${(stats.accepted_complaints / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#6366f1' }} title="Accepted" />
                  <div className="status-progress-segment" style={{ width: `${(stats.visit_scheduled / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#d97706' }} title="Scheduled Visit" />
                  <div className="status-progress-segment" style={{ width: `${(stats.in_progress / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#ea580c' }} title="In Progress" />
                  <div className="status-progress-segment" style={{ width: `${(stats.completed / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#16a34a' }} title="Completed" />
                  <div className="status-progress-segment" style={{ width: `${(stats.closed / (stats.total_complaints || 1)) * 100}%`, backgroundColor: '#475569' }} title="Closed" />
                </div>

                <div className="d-flex flex-wrap gap-3">
                  <span className="badge badge-status badge-new">New: {stats.new_complaints}</span>
                  <span className="badge badge-status badge-accepted">Accepted: {stats.accepted_complaints}</span>
                  <span className="badge badge-status badge-scheduled">Scheduled: {stats.visit_scheduled}</span>
                  <span className="badge badge-status badge-progress">In Progress: {stats.in_progress}</span>
                  <span className="badge badge-status badge-completed">Completed: {stats.completed}</span>
                  <span className="badge badge-status badge-closed">Closed: {stats.closed}</span>
                </div>
              </div>

              {/* Chart Visualization Section */}
              <div className="card glass-card p-4">
                <h6 className="heading-dark font-weight-bold mb-4">Analytics Bar Overview</h6>
                <div style={{ height: '300px' }}>
                  <Bar data={barChartData} options={{ maintainAspectRatio: false }} />
                </div>
              </div>

            </div>
          )}

          {/* TAB 2: COMPLAINTS MANAGEMENT */}
          {activeTab === 'complaints' && (
            <div className="animate-entrance">
              <div className="d-flex align-items-center justify-content-between mb-4">
                <div>
                  <h3 className="heading-dark font-weight-bold mb-1">Service Complaints Management</h3>
                  <p className="text-secondary small mb-0">Track lifecycle tickets, inspect AI assignment confidence, and reassign field engineers.</p>
                </div>
              </div>

              <div className="card glass-card p-0 overflow-hidden">
                <div className="table-responsive">
                  <table className="table-complaints-responsive">
                    <thead>
                      <tr>
                        <th style={{ width: '13%', minWidth: '130px' }}>Complaint ID</th>
                        <th style={{ width: '16%', minWidth: '150px' }}>Problem Category</th>
                        <th style={{ width: '25%', minWidth: '220px' }}>Location / District</th>
                        <th style={{ width: '12%', minWidth: '110px' }}>Status</th>
                        <th style={{ width: '18%', minWidth: '170px' }}>Assigned Specialist</th>
                        <th style={{ width: '8%', minWidth: '90px' }} className="text-center">AI Conf.</th>
                        <th style={{ width: '8%', minWidth: '130px' }}>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {complaints.map(c => {
                        let badgeClass = 'badge-new';
                        let rowClass = 'row-accent-new';
                        if (c.status === 'Assigned') { badgeClass = 'badge-accepted'; rowClass = 'row-accent-assigned'; }
                        else if (c.status === 'Accepted') { badgeClass = 'badge-scheduled'; rowClass = 'row-accent-scheduled'; }
                        else if (c.status === 'Completed' || c.status === 'Closed') { badgeClass = 'badge-completed'; rowClass = 'row-accent-completed'; }

                        const isLowConfidence = c.ai_confidence === 'Low' || c.ai_confidence_score === 'Low' || c.status === 'Engineer Assignment Pending' || c.department?.name === 'Admin Review / Unclassified';

                        return (
                          <tr key={c.id} className={rowClass}>
                            <td>
                              <span className="font-weight-bold text-cyan" style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.82rem' }}>{c.complaint_number}</span>
                              {c.image_reference && (
                                <button 
                                  className="btn btn-sm btn-obsidian-outline py-0 px-1 mt-1 d-inline-flex align-items-center gap-1 text-cyan" 
                                  style={{ fontSize: '0.68rem', padding: '1px 5px' }}
                                  onClick={() => {
                                    const backendBase = import.meta.env.VITE_API_URL?.replace('/api', '') || 'http://localhost:8000';
                                    const imgUrl = c.image_reference.startsWith('http') ? c.image_reference : `${backendBase}${c.image_reference}`;
                                    setImagePreviewModal(imgUrl);
                                  }}
                                  title="View Uploaded Inspection Photo"
                                >
                                  <Camera size={11} /> <span>Photo</span>
                                </button>
                              )}
                            </td>
                            <td>
                              <div className="font-weight-bold heading-dark" style={{ fontSize: '0.85rem' }}>{c.complaint_type}</div>
                              {c.ai_detected_problem && c.ai_detected_problem !== c.complaint_type && (
                                <small className="text-cyan d-block text-xs font-weight-medium">AI Diagnosis: {c.ai_detected_problem}</small>
                              )}
                              <small className="text-muted text-xs">{c.machine?.serial_number ? `Serial: ${c.machine.serial_number}` : ''}</small>
                              {isLowConfidence && (
                                <span className="badge bg-danger-subtle text-danger border border-danger-subtle d-inline-block mt-1" style={{ fontSize: '0.65rem', padding: '2px 6px' }}>
                                  ⚠️ Admin Review Required
                                </span>
                              )}
                            </td>
                            <td className="text-secondary" style={{ fontSize: '0.82rem', lineHeight: '1.4' }}>{formatAddress(c)}</td>
                            <td>
                              <span className={`badge badge-status ${badgeClass}`}>{c.status}</span>
                            </td>
                            <td>
                              <div className="font-weight-bold heading-dark" style={{ fontSize: '0.85rem' }}>{c.engineer ? c.engineer.name : 'Unassigned'}</div>
                              {c.assignment_reason && <small className="text-muted d-block mt-1 text-xs">{c.assignment_reason}</small>}
                            </td>
                            <td className="text-center">
                              {c.ai_confidence || c.ai_confidence_score ? (
                                <span className={`badge badge-status ${isLowConfidence ? 'badge-new' : 'badge-scheduled'}`} style={{ fontSize: '0.7rem' }}>
                                  {c.ai_confidence || c.ai_confidence_score}
                                </span>
                              ) : '-'}
                            </td>
                            <td>
                              <div className="action-buttons-cell">
                                <button 
                                  className="btn btn-sm btn-obsidian-outline py-1 px-2" 
                                  style={{ fontSize: '0.75rem', whiteSpace: 'nowrap' }}
                                  onClick={() => {
                                    setSelectedComplaint(c.id);
                                    setSelectedEngineer(c.engineer?.id || '');
                                    setReassignModalOpen(true);
                                  }}
                                >
                                  Reassign
                                </button>
                                <button 
                                  className="btn btn-sm btn-obsidian-danger py-1 px-2" 
                                  style={{ fontSize: '0.75rem', whiteSpace: 'nowrap' }}
                                  onClick={() => handleDeleteComplaint(c.id)}
                                >
                                  Delete
                                </button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: FIELD ENGINEERS DIRECTORY */}
          {activeTab === 'engineers' && (
            <div className="animate-entrance">
              <div className="d-flex align-items-center justify-content-between mb-4">
                <div>
                  <h3 className="heading-dark font-weight-bold mb-1">Field Engineers Directory</h3>
                  <p className="text-secondary small mb-0">Manage specialized engineering staff, portal access credentials, and regional availability.</p>
                </div>
                <button className="btn btn-obsidian-primary" onClick={() => setEngineerModalOpen(true)}>
                  <Plus size={18} /> Register Engineer
                </button>
              </div>

              <div className="card glass-card p-0 overflow-hidden">
                <div className="table-responsive">
                  <table className="table-obsidian">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Engineer Name</th>
                        <th>Username</th>
                        <th>Department</th>
                        <th>Specialization</th>
                        <th>Availability</th>
                      </tr>
                    </thead>
                    <tbody>
                      {engineers.map(e => (
                        <tr key={e.id}>
                          <td className="font-weight-bold heading-dark">#{e.id}</td>
                          <td className="font-weight-bold heading-dark">{e.name}</td>
                          <td>
                            <span className="serial-badge" style={{ fontSize: '0.8rem' }}>
                              {e.username || e.name.toLowerCase().replace(/\s+/g, '')}
                            </span>
                          </td>
                          <td className="text-secondary">{e.department}</td>
                          <td className="text-secondary">{e.specialization}</td>
                          <td>
                            <span className={`badge badge-status ${e.availability === 'Available' ? 'badge-completed' : 'badge-scheduled'}`}>
                              {e.availability}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: CUSTOMER ACCOUNTS */}
          {activeTab === 'customers' && (
            <div className="animate-entrance">
              <div className="d-flex align-items-center justify-content-between mb-4">
                <div>
                  <h3 className="heading-dark font-weight-bold mb-1">Customer Account Directory</h3>
                  <p className="text-secondary small mb-0">Manage registered client company details and primary contact numbers.</p>
                </div>
                <button className="btn btn-obsidian-primary" onClick={() => setCustomerModalOpen(true)}>
                  <Plus size={18} /> Add Customer
                </button>
              </div>

              <div className="card glass-card p-0 overflow-hidden">
                <div className="table-responsive">
                  <table className="table-obsidian">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Contact Name</th>
                        <th>Company Name</th>
                        <th>Phone</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {customers.map(c => (
                        <tr key={c.id}>
                          <td className="font-weight-bold heading-dark">#{c.id}</td>
                          <td className="font-weight-bold heading-dark">{c.name}</td>
                          <td className="text-secondary font-weight-semibold">{c.company_name}</td>
                          <td className="text-secondary">{c.phone}</td>
                          <td>
                            <button className="btn btn-sm btn-obsidian-danger" onClick={() => handleDeleteCustomer(c.id)}>
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 5: MACHINE REGISTRY */}
          {activeTab === 'machines' && (
            <div className="animate-entrance">
              <div className="d-flex align-items-center justify-content-between mb-4">
                <div>
                  <h3 className="heading-dark font-weight-bold mb-1">Machine Registry</h3>
                  <p className="text-secondary small mb-0">Hydraulic press fleet inventory, serial numbers, and customer assignments.</p>
                </div>
                <button className="btn btn-obsidian-primary" onClick={() => setMachineModalOpen(true)}>
                  <Plus size={18} /> Register Machine
                </button>
              </div>

              <div className="card glass-card p-0 overflow-hidden">
                <div className="table-responsive">
                  <table className="table-obsidian">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Machine Serial Number</th>
                        <th>Hydraulic Model</th>
                        <th>Assigned Client</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {machines.map(m => (
                        <tr key={m.id}>
                          <td className="font-weight-bold heading-dark">#{m.id}</td>
                          <td>
                            <span className="serial-badge">{m.serial_number}</span>
                          </td>
                          <td className="text-secondary font-weight-semibold">{m.model}</td>
                          <td className="heading-dark">{m.customer?.name || m.customer_id}</td>
                          <td>
                            <button className="btn btn-sm btn-obsidian-danger" onClick={() => handleDeleteMachine(m.id)}>
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

        </div>
      </main>

      {/* MODAL 1: REASSIGN ENGINEER */}
      {reassignModalOpen && (
        <div className="modal-overlay-obsidian">
          <div className="modal-card-obsidian">
            <div className="modal-header-obsidian">
              <h5 className="heading-dark font-weight-bold mb-0">Reassign Field Engineer</h5>
              <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setReassignModalOpen(false)}>✕</button>
            </div>
            <div className="modal-body-obsidian">
              <label className="small font-weight-bold text-uppercase text-secondary mb-2">Select Specialist Engineer</label>
              <select className="form-control form-control-obsidian" value={selectedEngineer} onChange={(e) => setSelectedEngineer(e.target.value)}>
                <option value="">-- Choose Field Specialist --</option>
                {engineers.map(e => (
                  <option key={e.id} value={e.id}>{e.name} ({e.specialization} - {e.availability})</option>
                ))}
              </select>
            </div>
            <div className="modal-footer-obsidian">
              <button type="button" className="btn btn-obsidian-outline" onClick={() => setReassignModalOpen(false)}>Cancel</button>
              <button type="button" className="btn btn-obsidian-primary" onClick={handleReassign} disabled={!selectedEngineer}>Confirm Reassignment</button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 2: ADD CUSTOMER */}
      {customerModalOpen && (
        <div className="modal-overlay-obsidian">
          <div className="modal-card-obsidian">
            <form onSubmit={handleAddCustomer}>
              <div className="modal-header-obsidian">
                <h5 className="heading-dark font-weight-bold mb-0">Register New Customer</h5>
                <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setCustomerModalOpen(false)}>✕</button>
              </div>
              <div className="modal-body-obsidian">
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Contact Name</label>
                  <input type="text" className="form-control form-control-obsidian" value={newCustomer.name} onChange={(e) => setNewCustomer({...newCustomer, name: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Company Name</label>
                  <input type="text" className="form-control form-control-obsidian" value={newCustomer.company_name} onChange={(e) => setNewCustomer({...newCustomer, company_name: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Phone Number</label>
                  <input type="text" className="form-control form-control-obsidian" value={newCustomer.phone} onChange={(e) => setNewCustomer({...newCustomer, phone: e.target.value})} required />
                </div>
              </div>
              <div className="modal-footer-obsidian">
                <button type="button" className="btn btn-obsidian-outline" onClick={() => setCustomerModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-obsidian-primary">Save Customer</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 3: REGISTER MACHINE */}
      {machineModalOpen && (
        <div className="modal-overlay-obsidian">
          <div className="modal-card-obsidian">
            <form onSubmit={handleAddMachine}>
              <div className="modal-header-obsidian">
                <h5 className="heading-dark font-weight-bold mb-0">Register Machinery Serial</h5>
                <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setMachineModalOpen(false)}>✕</button>
              </div>
              <div className="modal-body-obsidian">
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Serial Number</label>
                  <input type="text" className="form-control form-control-obsidian" placeholder="e.g. BH2026004" value={newMachine.serial_number} onChange={(e) => setNewMachine({...newMachine, serial_number: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Hydraulic Model</label>
                  <input type="text" className="form-control form-control-obsidian" placeholder="e.g. BH-500T Hydraulic Press" value={newMachine.model} onChange={(e) => setNewMachine({...newMachine, model: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Assign Client Account</label>
                  <select className="form-control form-control-obsidian" value={newMachine.customer_id} onChange={(e) => setNewMachine({...newMachine, customer_id: e.target.value})} required>
                    <option value="">-- Select Client --</option>
                    {customers.map(c => (
                      <option key={c.id} value={c.id}>{c.name} ({c.company_name})</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="modal-footer-obsidian">
                <button type="button" className="btn btn-obsidian-outline" onClick={() => setMachineModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-obsidian-primary">Register Machine</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 4: REGISTER ENGINEER */}
      {engineerModalOpen && (
        <div className="modal-overlay-obsidian">
          <div className="modal-card-obsidian">
            <form onSubmit={handleAddEngineer}>
              <div className="modal-header-obsidian">
                <h5 className="heading-dark font-weight-bold mb-0">Register Field Specialist</h5>
                <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setEngineerModalOpen(false)}>✕</button>
              </div>
              <div className="modal-body-obsidian">
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Full Name</label>
                  <input type="text" className="form-control form-control-obsidian" value={newEngineer.name} onChange={(e) => setNewEngineer({...newEngineer, name: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Department</label>
                  <select className="form-control form-control-obsidian" value={newEngineer.department_id} onChange={(e) => setNewEngineer({...newEngineer, department_id: e.target.value})} required>
                    <option value="">-- Select Department --</option>
                    {departments.map(d => (
                      <option key={d.id} value={d.id}>{d.name}</option>
                    ))}
                  </select>
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Specialization</label>
                  <input type="text" className="form-control form-control-obsidian" placeholder="e.g. Hydraulic Valves, Pressure Calibration" value={newEngineer.specialization} onChange={(e) => setNewEngineer({...newEngineer, specialization: e.target.value})} required />
                </div>
                <div className="mb-3">
                  <label className="small font-weight-bold text-uppercase text-secondary mb-1">Phone Number</label>
                  <input type="text" className="form-control form-control-obsidian" value={newEngineer.phone} onChange={(e) => setNewEngineer({...newEngineer, phone: e.target.value})} required />
                </div>
              </div>
              <div className="modal-footer-obsidian">
                <button type="button" className="btn btn-obsidian-outline" onClick={() => setEngineerModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-obsidian-primary">Register Engineer</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 5: IMAGE INSPECTION PREVIEW */}
      {imagePreviewModal && (
        <div className="modal-overlay-obsidian" onClick={() => setImagePreviewModal(null)}>
          <div className="modal-card-obsidian" style={{ maxWidth: '700px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header-obsidian">
              <h6 className="heading-dark font-weight-bold mb-0">📸 Machine Inspection Photo</h6>
              <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setImagePreviewModal(null)}>✕</button>
            </div>
            <div className="modal-body-obsidian text-center p-3">
              <img 
                src={imagePreviewModal} 
                alt="Machine Inspection Full" 
                style={{ maxWidth: '100%', maxHeight: '550px', borderRadius: '8px', objectFit: 'contain' }} 
              />
            </div>
            <div className="modal-footer-obsidian">
              <a href={imagePreviewModal} target="_blank" rel="noreferrer" className="btn btn-obsidian-outline btn-sm">
                <ExternalLink size={14} className="mr-1" /> Open in New Tab
              </a>
              <button type="button" className="btn btn-obsidian-primary btn-sm" onClick={() => setImagePreviewModal(null)}>Close</button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};


export default AdminDashboard;
