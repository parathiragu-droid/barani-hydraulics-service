import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  LogOut, Calendar, CheckCircle, Clock, FileText, Settings, User, 
  XCircle, AlertTriangle, MapPin, Wrench, ChevronRight, Camera, Sparkles, Eye, ExternalLink 
} from 'lucide-react';
import api from '../services/api';
import { formatAddress } from '../utils/addressFormatter';
import './EngineerDashboard.css';

const EngineerDashboard = () => {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [activeTab, setActiveTab] = useState('active'); // 'active' or 'completed'
  const [previewImageModal, setPreviewImageModal] = useState(null);
  
  // Forms state
  const [visitDate, setVisitDate] = useState('');
  const [visitTime, setVisitTime] = useState('');
  const [workDone, setWorkDone] = useState('');

  // Rejection modal state
  const [showRejectModal, setShowRejectModal] = useState(false);
  const [rejectReasonOption, setRejectReasonOption] = useState('On Leave / Unavailable');
  const [rejectCustomReason, setRejectCustomReason] = useState('');

  const navigate = useNavigate();
  const username = localStorage.getItem('username');

  useEffect(() => {
    fetchComplaints();
  }, []);

  const fetchComplaints = async () => {
    try {
      const res = await api.get('/engineers/my-complaints');
      setComplaints(res.data);
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.clear();
    navigate('/login');
  };

  const handleAccept = async (id) => {
    try {
      await api.post(`/engineers/${id}/accept`);
      fetchComplaints();
      setSelectedComplaint(null);
    } catch (err) {
      alert("Error accepting complaint");
    }
  };

  const handleReject = async (id) => {
    const finalReason = rejectReasonOption === 'Other Reason' 
      ? rejectCustomReason.trim() 
      : (rejectCustomReason.trim() ? `${rejectReasonOption} - ${rejectCustomReason.trim()}` : rejectReasonOption);
      
    if (!finalReason) {
      alert("Please select or enter a rejection reason.");
      return;
    }
    
    try {
      const res = await api.post(`/engineers/${id}/reject`, { reason: finalReason });
      alert(res.data.message || "Complaint rejected successfully.");
      setShowRejectModal(false);
      setRejectReasonOption('On Leave / Unavailable');
      setRejectCustomReason('');
      setSelectedComplaint(null);
      fetchComplaints();
    } catch (err) {
      alert(err.response?.data?.detail || "Error rejecting complaint");
    }
  };

  const handleSchedule = async (id) => {
    if (!visitDate || !visitTime) return alert("Select Date and Time");
    try {
      await api.post(`/engineers/${id}/schedule`, { visit_date: visitDate, visit_time: visitTime });
      fetchComplaints();
      setSelectedComplaint(null);
      setVisitDate('');
      setVisitTime('');
    } catch (err) {
      alert(err.response?.data?.detail || "Error scheduling visit");
    }
  };

  const handleStartWork = async (id) => {
    try {
      await api.post(`/engineers/${id}/start`);
      fetchComplaints();
      setSelectedComplaint(null);
    } catch (err) {
      alert("Error starting work");
    }
  };

  const handleCompleteWork = async (id) => {
    if (!workDone) return alert("Enter work done details");
    try {
      await api.post(`/engineers/${id}/complete`, { work_done: workDone });
      fetchComplaints();
      setSelectedComplaint(null);
      setWorkDone('');
    } catch (err) {
      alert("Error completing work");
    }
  };

  const handleCustomerNotAvailable = async (id) => {
    try {
      const res = await api.post(`/engineers/${id}/customer-not-available`);
      alert(res.data.message || "Visit marked as Customer Not Available. Service remains open for rescheduling.");
      fetchComplaints();
      setSelectedComplaint(null);
    } catch (err) {
      alert("Error updating status");
    }
  };

  const activeComplaints = complaints.filter(c => c.status !== 'Completed' && c.status !== 'Closed');
  const completedComplaints = complaints.filter(c => c.status === 'Completed' || c.status === 'Closed');
  const displayedComplaints = activeTab === 'active' ? activeComplaints : completedComplaints;

  return (
    <div className="engineer-layout">
      {/* Top Operational Field Navbar */}
      <nav className="navbar engineer-navbar sticky-top">
        <div className="d-flex align-items-center gap-3">
          <div className="eng-brand-icon">
            <Wrench size={20} />
          </div>
          <div>
            <span className="text-white font-weight-bold d-block" style={{ fontSize: '1.05rem', letterSpacing: '-0.01em' }}>BARANI HYDRAULICS</span>
            <span className="text-amber font-weight-bold text-uppercase" style={{ fontSize: '0.68rem', letterSpacing: '0.5px' }}>FIELD SERVICE WORKFORCE PLATFORM</span>
          </div>
        </div>
        
        <div className="d-flex align-items-center gap-3">
          <div className="eng-user-pill">
            <User size={16} className="text-cyan mr-2" />
            <span className="font-weight-bold text-white small">{username || 'Field Specialist'}</span>
          </div>
          <button onClick={handleLogout} className="btn btn-obsidian-danger btn-sm py-1 px-3">
            <LogOut size={16} /> Sign Out
          </button>
        </div>
      </nav>

      <div className="container-fluid flex-grow-1 p-0">
        <div className="row h-100 m-0">
          
          {/* Left Panel: Field Service Work Queue Timeline */}
          <div className="col-md-4 col-lg-3 p-0 sidebar-complaints-panel">
            <div className="p-3 border-bottom d-flex gap-2" style={{ backgroundColor: '#f8fafc', borderColor: '#e2e8f0' }}>
              <button 
                className={`btn btn-sm flex-grow-1 font-weight-bold eng-tab-btn ${activeTab === 'active' ? 'active' : ''}`}
                onClick={() => { setActiveTab('active'); setSelectedComplaint(null); }}
              >
                Active Tasks ({activeComplaints.length})
              </button>
              <button 
                className={`btn btn-sm flex-grow-1 font-weight-bold eng-tab-btn ${activeTab === 'completed' ? 'active' : ''}`}
                onClick={() => { setActiveTab('completed'); setSelectedComplaint(null); }}
              >
                Completed ({completedComplaints.length})
              </button>
            </div>

            {loading ? <p className="text-secondary p-4">Loading field queue...</p> : (
              <div className="complaint-list" style={{ height: 'calc(100vh - 120px)' }}>
                {displayedComplaints.length === 0 ? (
                  <div className="text-muted p-4 text-center">
                    {activeTab === 'active' ? 'No active service tasks in your queue.' : 'No completed service records.'}
                  </div>
                ) : (
                  displayedComplaints.map(c => {
                    let badgeClass = 'badge-new';
                    if (c.status === 'Assigned') badgeClass = 'badge-new';
                    else if (c.status === 'Accepted') badgeClass = 'badge-accepted';
                    else if (c.status === 'Visit Scheduled') badgeClass = 'badge-scheduled';
                    else if (c.status === 'In Progress') badgeClass = 'badge-progress';
                    else if (c.status === 'Completed' || c.status === 'Closed') badgeClass = 'badge-completed';

                    return (
                      <button 
                        key={c.id} 
                        className={`complaint-list-item ${selectedComplaint?.id === c.id ? 'active' : ''}`}
                        onClick={() => setSelectedComplaint(c)}
                      >
                        <div className="d-flex justify-content-between align-items-center mb-1">
                          <span className="font-weight-bold text-cyan" style={{ fontFamily: "'JetBrains Mono', monospace" }}>{c.complaint_number}</span>
                          <div className="d-flex align-items-center gap-1">
                            {c.image_reference && (
                              <span className="badge bg-cyan-subtle text-cyan" title="Image Inspection Attached" style={{ padding: '2px 5px', fontSize: '0.65rem' }}>
                                📸 Vision
                              </span>
                            )}
                            <span className={`badge badge-status ${badgeClass}`}>{c.status}</span>
                          </div>
                        </div>
                        <div className="font-weight-bold heading-dark small">{c.complaint_type}</div>
                        <div className="text-secondary text-xs d-flex align-items-center gap-1 mt-1">
                          <MapPin size={12} className="text-amber" />
                          <span>{formatAddress(c)}</span>
                        </div>
                      </button>
                    );
                  })
                )}
              </div>
            )}
          </div>

          {/* Right Main Spotlight Panel: Service Execution Console */}
          <div className="col-md-8 col-lg-9 p-0" style={{ backgroundColor: '#f8fafc' }}>
            {selectedComplaint ? (
              <div className="action-panel" style={{ height: 'calc(100vh - 62px)', overflowY: 'auto' }}>
                <div className="action-panel-header d-flex justify-content-between align-items-center">
                  <div>
                    <h5 className="heading-dark font-weight-bold mb-0">{selectedComplaint.complaint_number}</h5>
                    <small className="text-secondary">Registered: {new Date(selectedComplaint.created_at).toLocaleString()}</small>
                  </div>
                  <span className="badge badge-status badge-scheduled">{selectedComplaint.status}</span>
                </div>
                
                <div className="action-panel-body">
                  
                  {/* Service Ticket Details Block */}
                  <div className="info-block mb-3">
                    <div className="row g-3">
                      <div className="col-md-6">
                        <div className="info-label">Issue Category</div>
                        <div className="info-value font-weight-bold text-cyan">{selectedComplaint.complaint_type}</div>
                      </div>
                      <div className="col-md-6">
                        <div className="info-label">Machine Serial</div>
                        <div className="info-value font-weight-bold text-chocolate">{selectedComplaint.machine?.serial_number || 'N/A'}</div>
                      </div>
                      <div className="col-12">
                        <div className="info-label">Service Site Location</div>
                        <div className="info-value text-secondary">{formatAddress(selectedComplaint)}</div>
                      </div>
                      <div className="col-12">
                        <div className="info-label">Customer Description</div>
                        <div className="info-value text-secondary">{selectedComplaint.description || selectedComplaint.complaint_type}</div>
                      </div>
                    </div>
                  </div>

                  {/* AI Multimodal Image Analysis Block (If available) */}
                  {(selectedComplaint.image_reference || selectedComplaint.ai_detected_problem) && (
                    <div className="info-block mb-3" style={{ borderLeft: '4px solid #0284c7', background: '#ffffff' }}>
                      <div className="d-flex align-items-center justify-content-between mb-2">
                        <div className="d-flex align-items-center gap-2">
                          <Sparkles size={16} className="text-amber" />
                          <span className="font-weight-bold heading-dark small text-uppercase" style={{ letterSpacing: '0.4px' }}>
                            AI Multimodal Inspection Diagnosis
                          </span>
                        </div>
                        {selectedComplaint.ai_confidence && (
                          <span className="badge badge-status badge-scheduled" style={{ fontSize: '0.7rem' }}>
                            {selectedComplaint.ai_confidence} Confidence
                          </span>
                        )}
                      </div>

                      <div className="row g-3 align-items-center">
                        {selectedComplaint.image_reference && (
                          <div className="col-md-3 text-center">
                            {(() => {
                              const backendBase = import.meta.env.VITE_API_URL?.replace('/api', '') || 'http://localhost:8000';
                              const imgUrl = selectedComplaint.image_reference.startsWith('http') 
                                ? selectedComplaint.image_reference 
                                : `${backendBase}${selectedComplaint.image_reference}`;
                              return (
                                <div 
                                  className="position-relative cursor-pointer"
                                  style={{ borderRadius: '8px', overflow: 'hidden', border: '1px solid #cbd5e1', cursor: 'pointer' }}
                                  onClick={() => setPreviewImageModal(imgUrl)}
                                  title="Click to view full image"
                                >
                                  <img 
                                    src={imgUrl} 
                                    alt="Machine Inspection Preview" 
                                    style={{ width: '100%', height: '110px', objectFit: 'cover' }}
                                    onError={(e) => { e.target.style.display = 'none'; }}
                                  />
                                  <div className="position-absolute bottom-0 end-0 bg-dark text-white p-1" style={{ opacity: 0.8, fontSize: '0.65rem' }}>
                                    <Eye size={12} className="mr-1" /> View Photo
                                  </div>
                                </div>
                              );
                            })()}
                          </div>
                        )}

                        <div className={selectedComplaint.image_reference ? "col-md-9" : "col-12"}>
                          <div className="row g-2">
                            {selectedComplaint.ai_detected_problem && (
                              <div className="col-12">
                                <div className="info-label">AI Detected Problem</div>
                                <div className="info-value font-weight-bold text-cyan" style={{ fontSize: '0.9rem' }}>
                                  {selectedComplaint.ai_detected_problem}
                                </div>
                              </div>
                            )}
                            {selectedComplaint.ai_detected_department && (
                              <div className="col-sm-6">
                                <div className="info-label">Classified Department</div>
                                <div className="info-value text-dark font-weight-medium">
                                  {selectedComplaint.ai_detected_department}
                                </div>
                              </div>
                            )}
                            {selectedComplaint.ai_severity && (
                              <div className="col-sm-6">
                                <div className="info-label">Severity Assessment</div>
                                <div className="info-value">
                                  <span className="badge badge-status badge-new" style={{ fontSize: '0.72rem' }}>
                                    {selectedComplaint.ai_severity} Severity
                                  </span>
                                </div>
                              </div>
                            )}
                            {selectedComplaint.ai_analysis_summary && (
                              <div className="col-12">
                                <div className="info-label">AI Engineering Explanation</div>
                                <div className="info-value text-secondary small" style={{ lineHeight: '1.4', background: '#f8fafc', padding: '6px 10px', borderRadius: '6px' }}>
                                  {selectedComplaint.ai_analysis_summary}
                                </div>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Operational Service Actions */}
                  <div className="pt-2">
                    
                    {/* STATUS 1: ASSIGNED */}
                    {selectedComplaint.status === 'Assigned' && (
                      <div className="py-3">
                        {selectedComplaint.scheduled_visit_date && (
                          <div className="text-center mb-4 p-3 info-block">
                            <div className="text-secondary small font-weight-bold text-uppercase mb-1">Customer Preferred Visit Date</div>
                            <div className="h6 font-weight-bold text-cyan mb-0">
                              <Calendar size={16} className="mr-1" /> {selectedComplaint.scheduled_visit_date} at {selectedComplaint.scheduled_visit_time}
                            </div>
                          </div>
                        )}
                        <div className="d-flex justify-content-center gap-3">
                          <button 
                            onClick={() => handleAccept(selectedComplaint.id)} 
                            className="btn btn-obsidian-primary btn-lg px-4"
                          >
                            <CheckCircle size={20} /> ACCEPT TASK ASSIGNMENT
                          </button>
                          <button 
                            onClick={() => {
                              setRejectReasonOption('On Leave / Unavailable');
                              setRejectCustomReason('');
                              setShowRejectModal(true);
                            }} 
                            className="btn btn-obsidian-danger btn-lg px-4"
                          >
                            <XCircle size={20} /> REJECT TASK
                          </button>
                        </div>
                      </div>
                    )}

                    {/* STATUS 2: ACCEPTED → SCHEDULE VISIT */}
                    {selectedComplaint.status === 'Accepted' && (
                      <div className="timeline-form shadow-sm">
                        <div className="timeline-form-title text-cyan">
                          <Calendar size={20} className="mr-2" /> Schedule Visit Date & Time
                        </div>
                        <div className="row">
                          <div className="col-md-6 mb-3">
                            <label className="info-label">Date</label>
                            <input type="date" className="form-control form-control-obsidian" value={visitDate} onChange={e => setVisitDate(e.target.value)} />
                          </div>
                          <div className="col-md-6 mb-3">
                            <label className="info-label">Time</label>
                            <input type="time" className="form-control form-control-obsidian" value={visitTime} onChange={e => setVisitTime(e.target.value)} />
                          </div>
                        </div>
                        <button onClick={() => handleSchedule(selectedComplaint.id)} className="btn btn-obsidian-primary w-100 mt-2">
                          Confirm & Notify Customer Schedule
                        </button>
                      </div>
                    )}

                    {/* STATUS 3: VISIT SCHEDULED → START WORK */}
                    {selectedComplaint.status === 'Visit Scheduled' && (
                      <div className="info-block text-center py-5">
                        <h5 className="mb-3 heading-dark font-weight-bold">Ready for On-Site Field Deployment</h5>
                        <p className="text-secondary mb-4">Confirmed Visit: <strong className="text-cyan">{selectedComplaint.scheduled_visit_date} at {selectedComplaint.scheduled_visit_time}</strong></p>
                        <div className="d-flex justify-content-center gap-3">
                          <button onClick={() => handleStartWork(selectedComplaint.id)} className="btn btn-obsidian-primary btn-lg px-4">
                            <Clock size={20} /> INITIATE SERVICE WORK
                          </button>
                          <button onClick={() => handleCustomerNotAvailable(selectedComplaint.id)} className="btn btn-obsidian-outline btn-lg px-4">
                            <AlertTriangle size={20} className="text-amber" /> CUSTOMER NOT AVAILABLE
                          </button>
                        </div>
                      </div>
                    )}

                    {/* STATUS 4: IN PROGRESS → FINALIZE SERVICE */}
                    {selectedComplaint.status === 'In Progress' && (
                      <div className="timeline-form shadow-sm">
                        <div className="timeline-form-title text-cyan">
                          <FileText size={20} className="mr-2" /> Finalize Work Completion Report
                        </div>
                        <div className="form-group mb-4">
                          <label className="info-label">Technical Work Summary</label>
                          <textarea 
                            className="form-control form-control-obsidian" 
                            rows="4" 
                            placeholder="Detail hydraulic repairs, valve calibrations, oil replacements, and pressure test results..."
                            value={workDone}
                            onChange={e => setWorkDone(e.target.value)}
                          ></textarea>
                        </div>
                        <div className="d-flex gap-3">
                          <button onClick={() => handleCompleteWork(selectedComplaint.id)} className="btn btn-obsidian-primary flex-grow-1 py-3">
                            <CheckCircle size={20} /> SUBMIT & CLOSE SERVICE RECORD
                          </button>
                          <button onClick={() => handleCustomerNotAvailable(selectedComplaint.id)} className="btn btn-obsidian-outline px-3">
                            CUSTOMER NOT AVAILABLE
                          </button>
                        </div>
                      </div>
                    )}

                    {/* STATUS 5: CUSTOMER NOT AVAILABLE */}
                    {selectedComplaint.status === 'Customer Not Available' && (
                      <div className="info-block text-center py-5">
                        <h5 className="mb-2 text-amber font-weight-bold">Customer Not Available</h5>
                        <p className="text-secondary mb-0">Customer was unavailable on-site. The complaint ticket remains active for rescheduling.</p>
                      </div>
                    )}

                    {/* STATUS 6: COMPLETED */}
                    {(selectedComplaint.status === 'Completed' || selectedComplaint.status === 'Closed') && (
                      <div className="info-block" style={{ borderLeft: '4px solid #16a34a' }}>
                        <h6 className="font-weight-bold d-flex align-items-center text-success mb-3">
                          <CheckCircle className="mr-2" /> Service Work Completed & Verified
                        </h6>
                        <div className="info-label">Technical Summary Record</div>
                        <p className="mb-0 text-secondary" style={{ lineHeight: '1.6' }}>{selectedComplaint.work_done}</p>
                      </div>
                    )}

                  </div>
                </div>
              </div>
            ) : (
              <div className="d-flex align-items-center justify-content-center h-100">
                <div className="text-center p-5 info-block">
                  <Wrench size={40} className="text-cyan mb-3" />
                  <h5 className="heading-dark font-weight-bold mb-1">Select a task from the list</h5>
                  <p className="text-secondary small mb-0">Choose an active service ticket to view details and execute on-site work actions.</p>
                </div>
              </div>
            )}
          </div>

        </div>
      </div>

      {/* REJECTION MODAL */}
      {showRejectModal && (
        <div className="modal-overlay-obsidian">
          <div className="modal-card-obsidian">
            <div className="modal-header-obsidian">
              <h5 className="heading-dark font-weight-bold mb-0">Reject Task Assignment</h5>
              <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setShowRejectModal(false)}>✕</button>
            </div>
            <div className="modal-body-obsidian">
              <p className="text-secondary small mb-3">
                Selecting rejection will trigger automatic AI re-assignment to another available field specialist in your department.
              </p>
              
              <div className="mb-3">
                <label className="small font-weight-bold text-uppercase text-secondary mb-1">Primary Reason</label>
                <select 
                  className="form-control form-control-obsidian" 
                  value={rejectReasonOption} 
                  onChange={(e) => setRejectReasonOption(e.target.value)}
                >
                  <option value="On Leave / Unavailable">On Leave / Unavailable</option>
                  <option value="Location Out of Coverage Area">Location Out of Coverage Area</option>
                  <option value="High Workload / Currently Busy">High Workload / Currently Busy</option>
                  <option value="Required Skill / Equipment Mismatch">Required Skill / Equipment Mismatch</option>
                  <option value="Other Reason">Other Reason (Specify below)</option>
                </select>
              </div>

              <div className="mb-3">
                <label className="small font-weight-bold text-uppercase text-secondary mb-1">Additional Details</label>
                <textarea 
                  className="form-control form-control-obsidian"
                  rows="3"
                  placeholder="Specify context for reassignment..."
                  value={rejectCustomReason}
                  onChange={(e) => setRejectCustomReason(e.target.value)}
                ></textarea>
              </div>
            </div>
            <div className="modal-footer-obsidian">
              <button type="button" className="btn btn-obsidian-outline" onClick={() => setShowRejectModal(false)}>Cancel</button>
              <button type="button" className="btn btn-obsidian-danger" onClick={() => handleReject(selectedComplaint.id)}>Confirm & Reassign via AI</button>
            </div>
          </div>
        </div>
      )}

      {/* IMAGE PREVIEW MODAL */}
      {previewImageModal && (
        <div className="modal-overlay-obsidian" onClick={() => setPreviewImageModal(null)}>
          <div className="modal-card-obsidian" style={{ maxWidth: '700px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header-obsidian">
              <h6 className="heading-dark font-weight-bold mb-0">📸 Machine Component Inspection Photo</h6>
              <button type="button" className="btn-close text-secondary border-0 bg-transparent" onClick={() => setPreviewImageModal(null)}>✕</button>
            </div>
            <div className="modal-body-obsidian text-center p-3">
              <img 
                src={previewImageModal} 
                alt="Machine Inspection Full" 
                style={{ maxWidth: '100%', maxHeight: '550px', borderRadius: '8px', objectFit: 'contain' }} 
              />
            </div>
            <div className="modal-footer-obsidian">
              <a href={previewImageModal} target="_blank" rel="noreferrer" className="btn btn-obsidian-outline btn-sm">
                <ExternalLink size={14} className="mr-1" /> Open in New Tab
              </a>
              <button type="button" className="btn btn-obsidian-primary btn-sm" onClick={() => setPreviewImageModal(null)}>Close</button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};


export default EngineerDashboard;
