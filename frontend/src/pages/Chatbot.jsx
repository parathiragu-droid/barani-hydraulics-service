import React, { useState, useEffect, useRef } from 'react';
import { 
  Send, User, Bot, Wrench, ShieldCheck, ArrowLeft, RefreshCw, 
  PhoneCall, FileText, CheckCircle, Calendar, Clock, AlertTriangle, 
  UserCheck, History, Building, CheckCircle2, RotateCcw, ThumbsUp,
  Camera, Image as ImageIcon, UploadCloud, Sparkles, X, Eye, FileCheck, Check
} from 'lucide-react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import { formatAddress } from '../utils/addressFormatter';
import './Chatbot.css';

const PREDEFINED_COMPLAINTS = [
  "Machine is not working",
  "Machine is making abnormal noise",
  "Machine is vibrating heavily",
  "Hydraulic pressure is low",
  "Hydraulic oil is leaking",
  "Oil flow is very low",
  "Hydraulic pump is not working",
  "PLC is showing an error",
  "HMI is not working",
  "HMI display is blank",
  "Machine is showing an alarm",
  "Control panel is not working",
  "Panel wiring problem",
  "Fuse is getting damaged",
  "Relay/contactor problem",
  "Machine alignment problem",
  "Machine assembly is loose",
  "Machine component is damaged",
  "Machine frame is damaged",
  "Welding joint is broken",
  "Shaft is damaged",
  "Bush is damaged",
  "Bore/diameter problem",
  "Machined component is not fitting",
  "Machine drawing has an error",
  "Dimension is incorrect",
  "Need modification in machine design",
  "Need a replacement component",
  "Machine installation problem",
  "Machine is not giving proper output",
  "Other Problem"
];

const Chatbot = () => {
  const [messages, setMessages] = useState([
    { 
      sender: 'bot', 
      text: '👋 Welcome to Barani Hydraulics Interactive Customer Service Portal.\n\nHow can we assist you with your hydraulic machine today?', 
      isOptions: true, 
      options: ['Register Complaint', 'Track Complaint'] 
    }
  ]);
  const [inputText, setInputText] = useState('');
  const [flowState, setFlowState] = useState('MAIN_MENU');
  
  // Data tracking
  const [serialNumber, setSerialNumber] = useState('');
  const [machineInfo, setMachineInfo] = useState(null);
  const [customerDetails, setCustomerDetails] = useState(null);
  const [repairHistory, setRepairHistory] = useState([]);
  
  const [problemRelation, setProblemRelation] = useState(''); // 'Same Problem' | 'New Problem'
  const [complaintType, setComplaintType] = useState('');
  const [description, setDescription] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [locAddress, setLocAddress] = useState('');

  // AI Image Analysis State
  const [selectedImageFile, setSelectedImageFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState(null);
  const [imageDescription, setImageDescription] = useState('');
  const [isAnalyzingImage, setIsAnalyzingImage] = useState(false);
  const [aiAnalysisResult, setAiAnalysisResult] = useState(null);
  const [imageReference, setImageReference] = useState(null);
  const [aiDetectedProblem, setAiDetectedProblem] = useState('');
  const [aiDetectedDept, setAiDetectedDept] = useState('');
  const [aiSeverity, setAiSeverity] = useState('Medium');
  const [aiConfidence, setAiConfidence] = useState('High');
  const [aiAnalysisSummary, setAiAnalysisSummary] = useState('');

  const fileInputRef = useRef(null);

  // Structured Location tracking
  const [locDoorNo, setLocDoorNo] = useState('');
  const [locStreet, setLocStreet] = useState('');
  const [locArea, setLocArea] = useState('');
  const [locCity, setLocCity] = useState('');
  const [locDistrict, setLocDistrict] = useState('');
  const [locState, setLocState] = useState('');
  const [locCountry, setLocCountry] = useState('India');
  const [locPincode, setLocPincode] = useState('');
  
  // Assignment tracking
  const [assignedDeptId, setAssignedDeptId] = useState(null);
  const [assignedDeptName, setAssignedDeptName] = useState('');
  const [assignedEngineerId, setAssignedEngineerId] = useState(null);
  const [assignedEngineerName, setAssignedEngineerName] = useState('');
  const [assignmentStatus, setAssignmentStatus] = useState('New');
  const [assignmentReason, setAssignmentReason] = useState('');
  const [matchingSkills, setMatchingSkills] = useState('');
  const [confidenceScore, setConfidenceScore] = useState('High');


  // Tracking & Schedule
  const [trackingId, setTrackingId] = useState('');
  const [scheduledVisitDate, setScheduledVisitDate] = useState('');
  const [scheduledVisitTime, setScheduledVisitTime] = useState('');
  const [rescheduleReason, setRescheduleReason] = useState('');
  const [availableSlots, setAvailableSlots] = useState([]);
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [trackedComplaint, setTrackedComplaint] = useState(null);

  const generateAvailableSlots = () => {
    const slots = [];
    const now = new Date();
    const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const times = ["10:00 AM", "02:00 PM", "11:00 AM", "03:30 PM"];
    
    for (let i = 1; i <= 4; i++) {
      const slotDate = new Date();
      slotDate.setDate(now.getDate() + i);
      
      const year = slotDate.getFullYear();
      const month = String(slotDate.getMonth() + 1).padStart(2, '0');
      const day = String(slotDate.getDate()).padStart(2, '0');
      const dateStr = `${year}-${month}-${day}`;
      
      const displayDate = `${slotDate.getDate()} ${monthNames[slotDate.getMonth()]}`;
      const displayTime = times[(i - 1) % times.length];
      
      slots.push({
        dateStr,
        displayDate,
        displayTime,
        label: `${displayDate} – ${displayTime}`
      });
    }
    return slots;
  };

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const addMessage = (sender, text, isOptions = false, options = [], customUI = null, uiType = null) => {
    setMessages(prev => [...prev, { sender, text, isOptions, options, customUI, uiType }]);
  };

  const handleOptionClick = (option) => {
    addMessage('user', option);
    processFlow(option);
  };

  const handleSend = (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    addMessage('user', inputText);
    processFlow(inputText);
    setInputText('');
  };

  const resetToMainMenu = () => {
    setFlowState('MAIN_MENU');
    setSerialNumber('');
    setMachineInfo(null);
    setCustomerDetails(null);
    setRepairHistory([]);
    setProblemRelation('');
    setComplaintType('');
    setDescription('');
    setSelectedImageFile(null);
    setImagePreviewUrl(null);
    setImageDescription('');
    setAiAnalysisResult(null);
    setImageReference(null);
    setAiDetectedProblem('');
    setAiDetectedDept('');
    setAiSeverity('Medium');
    setAiConfidence('High');
    setAiAnalysisSummary('');
    setTrackedComplaint(null);
    addMessage('bot', 'Is there anything else I can assist you with?', true, ['Register Complaint', 'Track Complaint']);
  };

  const handleFileSelect = (file) => {
    if (!file) return;
    const validExtensions = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'application/pdf'];
    if (!validExtensions.includes(file.type) && !/\.(jpg|jpeg|png|webp|pdf)$/i.test(file.name)) {
      alert("Please upload a valid image file (JPG, PNG, WEBP, or PDF).");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      alert("File size exceeds 10 MB limit. Please select a smaller file.");
      return;
    }
    setSelectedImageFile(file);
    if (file.type === 'application/pdf' || file.name.endsWith('.pdf')) {
      setImagePreviewUrl('https://placehold.co/400x300/1e293b/38bdf8?text=PDF+Document');
    } else {
      const preview = URL.createObjectURL(file);
      setImagePreviewUrl(preview);
    }
  };

  const handleAnalyzeImageSubmit = async () => {
    if (!selectedImageFile) return;
    setIsAnalyzingImage(true);
    addMessage('bot', '🤖 AI Multimodal Vision is analyzing component image...');

    try {
      const formData = new FormData();
      formData.append('file', selectedImageFile);
      if (imageDescription && imageDescription.trim()) {
        formData.append('description', imageDescription.trim());
      }
      if (serialNumber) {
        formData.append('serial_number', serialNumber);
      }

      // Do NOT specify explicit Content-Type so browser sets correct multipart boundary
      const res = await api.post('/chatbot/analyze-image', formData);

      const analysis = res.data;
      setAiAnalysisResult(analysis);
      setImageReference(analysis.image_reference);
      setAiDetectedProblem(analysis.problem_detected);
      setAiDetectedDept(analysis.department);
      setAiSeverity(analysis.severity);
      setAiConfidence(analysis.confidence_level || 'High');
      setAiAnalysisSummary(analysis.explanation);

      // Pre-set complaint details
      setComplaintType(analysis.problem_detected);
      setDescription(analysis.explanation);
      setAssignedDeptId(analysis.department_id);
      setAssignedDeptName(analysis.department);
      setAssignedEngineerId(analysis.assigned_engineer_id);
      setAssignedEngineerName(analysis.assigned_engineer_name || '');
      setAssignmentReason(analysis.assignment_reason || '');
      setMatchingSkills(analysis.matching_skills || '');
      setConfidenceScore(analysis.confidence_level || 'High');

      const resultUI = renderAIAnalysisResultCard(analysis);
      addMessage('bot', '✅ AI Image Analysis Completed!', false, [], resultUI);

      addMessage('bot', 'Does this AI diagnosis look correct for your machine problem?', true, [
        '✅ Yes, Confirm & Proceed',
        '✏️ No, Edit / Describe Manually'
      ]);
      setFlowState('REGISTER_AI_CONFIRMATION');

    } catch (err) {
      const errorMsg = extractErrorMessage(err, 'Unable to analyze image. Falling back to manual problem description.');
      addMessage('bot', `⚠️ ${errorMsg}\n\nPlease choose a problem from the list or describe manually:`, true, PREDEFINED_COMPLAINTS);
      setFlowState('REGISTER_TYPE');
    } finally {
      setIsAnalyzingImage(false);
    }
  };

  const renderImageUploadCard = () => {
    return (
      <div className="image-upload-card">
        <div className="image-upload-header">
          <div className="d-flex align-items-center gap-2">
            <Camera size={18} className="text-cyan" />
            <span className="font-weight-bold heading-dark">AI Machine Inspection & Image Upload</span>
          </div>
          <span className="badge badge-ai-mode">Multimodal Vision</span>
        </div>
        <p className="text-secondary small mb-3">
          Upload a photo or diagram of the affected machine component (e.g. pump, cylinder, valve, manifold, panel wiring, frame weld). Supported formats: JPG, PNG, WEBP, PDF (Max 10 MB).
        </p>

        {!imagePreviewUrl ? (
          <label 
            htmlFor="machine-inspection-file-input"
            className="image-dropzone d-block"
            onDragOver={(e) => { e.preventDefault(); }}
            onDrop={(e) => {
              e.preventDefault();
              if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                handleFileSelect(e.dataTransfer.files[0]);
              }
            }}
            style={{ cursor: 'pointer' }}
          >
            <input 
              id="machine-inspection-file-input"
              type="file" 
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) {
                  handleFileSelect(e.target.files[0]);
                }
              }}
              accept="image/jpeg,image/png,image/webp,application/pdf" 
              style={{ display: 'none' }} 
            />
            <div className="dropzone-icon-wrap">
              <UploadCloud size={28} className="text-cyan" />
            </div>
            <div className="dropzone-title">Click to Browse or Drag & Drop Image</div>
            <div className="dropzone-subtitle">JPG, PNG, WEBP, or PDF up to 10 MB</div>
          </label>
        ) : (
          <div className="image-preview-container">
            <div className="image-preview-wrapper">
              <img src={imagePreviewUrl} alt="Machine component preview" className="image-preview-img" />
              <button 
                type="button"
                className="btn-remove-image" 
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  setSelectedImageFile(null);
                  setImagePreviewUrl(null);
                }}
                title="Remove image"
              >
                <X size={14} />
              </button>
            </div>
            <div className="image-file-info">
              <div className="file-name font-weight-bold text-dark">{selectedImageFile?.name}</div>
              <div className="file-size text-muted small">
                {((selectedImageFile?.size || 0) / (1024 * 1024)).toFixed(2)} MB • {selectedImageFile?.type || 'Image'}
              </div>
            </div>
          </div>
        )}

        {(flowState === 'REGISTER_TEXT_AND_IMAGE' || flowState === 'REGISTER_IMAGE_UPLOAD') && (
          <div className="mt-3">
            <label className="info-label small mb-1">Optional Problem Note / Customer Description:</label>
            <input 
              type="text" 
              className="form-control form-control-obsidian form-control-sm" 
              placeholder="e.g. Unusual noise and oil pooling noticed around valve manifold"
              value={imageDescription}
              onChange={(e) => setImageDescription(e.target.value)}
            />
          </div>
        )}

        <div className="d-flex gap-2 mt-3">
          <button 
            type="button"
            className="btn btn-obsidian-primary flex-grow-1 d-flex align-items-center justify-content-center gap-2"
            onClick={handleAnalyzeImageSubmit}
            disabled={!selectedImageFile || isAnalyzingImage}
          >
            {isAnalyzingImage ? (
              <>
                <span className="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
                <span>Analyzing Image with AI...</span>
              </>
            ) : (
              <>
                <Sparkles size={16} />
                <span>Analyze Image with AI</span>
              </>
            )}
          </button>
          <button 
            type="button"
            className="btn btn-obsidian-outline btn-sm"
            onClick={() => {
              setSelectedImageFile(null);
              setImagePreviewUrl(null);
              addMessage('bot', 'Switched to manual problem selection:', true, PREDEFINED_COMPLAINTS);
              setFlowState('REGISTER_TYPE');
            }}
          >
            Skip to List
          </button>
        </div>
      </div>
    );
  };


  const renderAIAnalysisResultCard = (analysis) => {
    const confPct = Math.round((analysis.confidence || 0.85) * 100);
    const isHigh = analysis.confidence_level === 'High' || confPct >= 80;
    const isMed = analysis.confidence_level === 'Medium' || (confPct >= 60 && confPct < 80);
    
    return (
      <div className="ai-result-card">
        <div className="ai-result-header">
          <div className="d-flex align-items-center gap-2">
            <div className="ai-sparkle-pill">
              <Sparkles size={16} className="text-amber" />
            </div>
            <div>
              <h6 className="heading-dark font-weight-bold mb-0">Multimodal AI Inspection Diagnosis</h6>
              <small className="text-muted">Barani Intelligent Component Analyzer</small>
            </div>
          </div>
          <span className={`badge badge-confidence ${isHigh ? 'badge-conf-high' : isMed ? 'badge-conf-med' : 'badge-conf-low'}`}>
            {confPct}% Confidence ({analysis.confidence_level || 'High'})
          </span>
        </div>

        <div className="ai-result-grid">
          <div className="ai-grid-item">
            <div className="ai-label">Detected Component</div>
            <div className="ai-value font-weight-bold text-dark">{analysis.component || 'Hydraulic Component'}</div>
          </div>
          <div className="ai-grid-item">
            <div className="ai-label">Severity Level</div>
            <div className="ai-value">
              <span className={`badge badge-severity badge-sev-${(analysis.severity || 'medium').toLowerCase()}`}>
                {analysis.severity || 'Medium'}
              </span>
            </div>
          </div>
          <div className="ai-grid-item full-width">
            <div className="ai-label">Detected Problem (Visible Condition)</div>
            <div className="ai-value font-weight-bold text-cyan">{analysis.problem_detected}</div>
          </div>
          <div className="ai-grid-item full-width">
            <div className="ai-label">Classified Department</div>
            <div className="ai-value font-weight-bold text-amber-dark">{analysis.department}</div>
          </div>

          {analysis.visible_damage && analysis.visible_damage.length > 0 && (
            <div className="ai-grid-item full-width">
              <div className="ai-label">Diagnostic Findings & Observations</div>
              <ul className="ai-findings-list mb-0">
                {analysis.visible_damage.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {analysis.explanation && (
            <div className="ai-grid-item full-width">
              <div className="ai-label">AI Engineering Explanation</div>
              <div className="ai-explanation-text">{analysis.explanation}</div>
            </div>
          )}
        </div>

        {analysis.assigned_engineer_name && (
          <div className="dept-engineer-box mt-3">
            <div className="font-weight-bold text-dark mb-1">
              🏭 Routed Department: <span className="text-cyan">{analysis.department}</span>
            </div>
            <div className="font-weight-bold text-dark">
              👨‍🔧 Recommended Specialist: <span className="text-success">{analysis.assigned_engineer_name}</span>
            </div>
            {analysis.assignment_reason && <div className="text-muted small mt-1">Note: {analysis.assignment_reason}</div>}
          </div>
        )}
      </div>
    );
  };


  const extractErrorMessage = (err, defaultMsg = 'An error occurred. Please try again.') => {
    if (err.response?.data?.detail) {
      if (Array.isArray(err.response.data.detail)) {
        return err.response.data.detail.map(d => d.msg || (typeof d === 'string' ? d : JSON.stringify(d))).join(', ');
      }
      if (typeof err.response.data.detail === 'string') {
        return err.response.data.detail;
      }
    }
    if (err.response?.data?.message) {
      return err.response.data.message;
    }
    if (err.message && err.message !== 'Network Error') {
      return err.message;
    }
    return defaultMsg;
  };

  const isValidDescription = (text) => {
    if (!text) return false;
    const trimmed = text.trim();
    if (trimmed.length < 3) return false;
    const lower = trimmed.toLowerCase();
    const mashing_patterns = ['asdf', 'qwer', 'zxcv', 'hjkl', 'dfgh', 'ghjk', 'vbnm', '1234', '0987'];
    for (let pattern of mashing_patterns) {
      if (lower.includes(pattern)) return false;
    }
    if (/(.)\1{3,}/.test(lower)) return false;
    return true;
  };

  // Perform AI Department Identification and Engineer Assignment
  const performAnalysisAndAssignment = async (typeVal, descVal) => {
    addMessage('bot', '⏳ Identifying Department and selecting suitable Engineer...');
    try {
      const res = await api.post('/chatbot/analyze-and-assign', {
        serial_number: serialNumber,
        complaint_type: typeVal,
        description: descVal
      });

      if (res.data.success === false && res.data.error_type === 'meaningless_input') {
        addMessage('bot', 'Please describe your issue clearly so that we can understand and assist you better.');
        setFlowState('REGISTER_DESC');
        return;
      }

      const {
        department_id,
        department_name,
        engineer_id,
        engineer_name,
        status,
        reason,
        matching_skills,
        confidence_score
      } = res.data;

      setAssignedDeptId(department_id);
      setAssignedDeptName(department_name || 'Admin Review');
      setAssignedEngineerId(engineer_id);
      setAssignedEngineerName(engineer_name || '');
      setAssignmentStatus(status || (engineer_id ? 'Assigned' : 'Engineer Assignment Pending'));
      setAssignmentReason(reason || '');
      setMatchingSkills(matching_skills || '');
      setConfidenceScore(confidence_score || 'High');

      // Display Department Identification & Engineer Assignment Card
      const deptEngineerUI = (
        <div className="dept-engineer-box">
          <div className="font-weight-bold text-dark mb-1">
            🏭 Department Identification: <span className="text-cyan">{department_name || 'Hydraulic Systems'}</span>
          </div>
          <div className="font-weight-bold text-dark">
            👨‍🔧 Engineer Assignment: <span className="text-success">{engineer_name || 'Assigned Specialist'}</span>
          </div>
          {reason && <div className="text-muted small mt-1">Note: {reason}</div>}
        </div>
      );

      addMessage('bot', '✅ Department Identification & Engineer Assignment Completed!', false, [], deptEngineerUI);

      // Offer Available Service Slots
      const slots = generateAvailableSlots();
      setAvailableSlots(slots);
      const slotLabels = slots.map(s => s.label);
      slotLabels.push('Custom Date & Time');

      addMessage('bot', '📅 Please select your preferred Service Visit Date & Time:', true, slotLabels);
      setFlowState('REGISTER_SERVICE_DATETIME');

    } catch (err) {
      const errorDetail = extractErrorMessage(err, 'Could not analyze complaint. Please try again.');
      addMessage('bot', `❌ ${errorDetail}`);
      resetToMainMenu();
    }
  };

  // Confirm schedule visit helper
  const confirmVisitSchedule = async (cmpId, vDate, vTime, displayD, reason = '') => {
    addMessage('bot', '⏳ Updating Engineer Schedule & Tracking...');
    try {
      const res = await api.post('/chatbot/schedule-visit', {
        complaint_number: cmpId,
        visit_date: vDate,
        visit_time: vTime,
        reschedule_reason: reason || rescheduleReason || undefined
      });

      if (res.data.success) {
        setScheduledVisitDate(res.data.scheduled_visit_date || vDate);
        setScheduledVisitTime(res.data.scheduled_visit_time || vTime);

        const confirmedMsg = `✅ Engineer Schedule Updated!\n\n📅 New Service Visit Date: ${res.data.scheduled_visit_date || vDate}\n⏰ Time: ${res.data.scheduled_visit_time || vTime}\n\nTracking Updated! Our engineer has been notified of your confirmed visit schedule.`;
        addMessage('bot', confirmedMsg);

        // Show Lifecycle Timeline
        const timelineUI = renderLifecycleTimeline("Visit Scheduled");
        addMessage('bot', '📊 Service Lifecycle Status:', false, [], timelineUI);

        setTimeout(() => resetToMainMenu(), 5000);
      } else {
        addMessage('bot', '❌ Could not save visit schedule. Please try again.');
        resetToMainMenu();
      }
    } catch (err) {
      const errorDetail = extractErrorMessage(err, 'Scheduling failed. Please check the date and time and try again.');
      addMessage('bot', `❌ ${errorDetail}`);
      showAlternativeSlotsOptions();
    }
  };

  const showAlternativeSlotsOptions = () => {
    const slots = generateAvailableSlots();
    setAvailableSlots(slots);
    const optionLabels = slots.map(s => s.label);
    optionLabels.push('Custom Date & Time');
    addMessage('bot', 'Please select a new available Service Visit slot:', true, optionLabels);
    setFlowState('SCHEDULING_SELECT_SLOT');
  };

  // Render Repair History Table
  const renderRepairHistoryUI = (historyList) => {
    if (!historyList || historyList.length === 0) {
      return (
        <div className="history-section">
          <div className="history-title">
            <History size={16} className="text-cyan" />
            <span>Previous Repair History</span>
          </div>
          <div className="text-muted small">No previous repair history found for this machine serial number.</div>
        </div>
      );
    }

    return (
      <div className="history-section">
        <div className="history-title">
          <History size={16} className="text-cyan" />
          <span>Previous Repair History ({historyList.length} Records)</span>
        </div>
        <div className="history-table-wrapper">
          <table className="history-table">
            <thead>
              <tr>
                <th>Ticket ID</th>
                <th>Date</th>
                <th>Problem Issue</th>
                <th>Dept / Engineer</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {historyList.map((item, idx) => (
                <tr key={idx}>
                  <td className="font-weight-bold text-cyan">{item.complaint_number}</td>
                  <td>{item.date}</td>
                  <td>{item.issue}</td>
                  <td>{item.engineer !== 'Unassigned' ? item.engineer : item.department}</td>
                  <td>
                    <span className={`badge badge-status ${item.status === 'Completed' || item.status === 'Closed' ? 'badge-completed' : 'badge-scheduled'}`}>
                      {item.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  // Render Machine & Customer Details Card
  const renderCustomerMachineDetailsCard = (mInfo, cDetails, history) => {
    const custName = cDetails?.name || mInfo?.customer?.name || "Customer";
    const compName = cDetails?.company_name || mInfo?.customer?.company_name || "Barani Hydraulics India Private Limited";
    const phoneVal = cDetails?.phone || phoneNumber || '9876543210';
    const addressVal = cDetails?.address || locAddress || (cDetails?.city && cDetails?.city !== 'Chennai' ? `${cDetails.city}, ${cDetails.state || 'Tamil Nadu'}, India` : 'No. 14, MGR Salai, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India');

    return (
      <div className="workflow-card">
        <div className="workflow-card-header">
          <Wrench size={18} />
          <span>Customer & Machine Details</span>
        </div>
        <div className="details-grid">
          <div className="detail-item">
            <div className="detail-label">Customer Name</div>
            <div className="detail-value text-cyan font-weight-bold">{custName}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Company Name</div>
            <div className="detail-value">{compName}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Machine Serial</div>
            <div className="detail-value text-cyan">{mInfo?.serial_number || serialNumber}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Machine Model</div>
            <div className="detail-value">{mInfo?.model || `BH Hydraulic Press (${mInfo?.serial_number || serialNumber})`}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Warranty Status</div>
            <div className="detail-value text-success">{mInfo?.warranty_status || 'Active Warranty'}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Contact Phone</div>
            <div className="detail-value">{phoneVal}</div>
          </div>
          <div className="detail-item">
            <div className="detail-label">Location / Address</div>
            <div className="detail-value">{addressVal}</div>
          </div>
        </div>

        {renderRepairHistoryUI(history)}
      </div>
    );
  };

  // Render Lifecycle Progress Timeline
  const renderLifecycleTimeline = (currentStatus) => {
    const stages = [
      { id: 'Visit Scheduled', label: 'Visit Scheduled' },
      { id: 'Engineer Visit', label: 'Engineer Visit' },
      { id: 'In Progress', label: 'In Progress' },
      { id: 'Completed', label: 'Completed' },
      { id: 'Closed', label: 'Closed' }
    ];

    const getStageState = (stageId, index) => {
      const statusOrder = ['Visit Scheduled', 'Accepted', 'Assigned', 'Rescheduled', 'In Progress', 'Completed', 'Closed'];
      const currentIndex = statusOrder.indexOf(currentStatus);

      if (currentStatus === stageId || (stageId === 'Engineer Visit' && currentStatus === 'Accepted')) {
        return 'active';
      }
      if (currentIndex > index) {
        return 'completed';
      }
      return '';
    };

    return (
      <div className="lifecycle-timeline">
        {stages.map((stg, i) => {
          const stateClass = getStageState(stg.id, i);
          return (
            <div key={i} className={`timeline-step ${stateClass}`}>
              <div className="timeline-dot">
                {stateClass === 'completed' ? '✓' : i + 1}
              </div>
              <div className="timeline-label">{stg.label}</div>
            </div>
          );
        })}
      </div>
    );
  };

  // Process Interactive Flow Steps matching EXACT User Prompt Flowchart
  const processFlow = async (input) => {
    try {
      switch (flowState) {
        
        // ----------------------------------------------------
        // INITIAL MAIN MENU
        // ----------------------------------------------------
        case 'MAIN_MENU':
          if (input === 'Register Complaint') {
            addMessage('bot', 'Please enter your Machine Serial Number (e.g., BH2026001):');
            setFlowState('REGISTER_SERIAL');
          } else if (input === 'Track Complaint') {
            addMessage('bot', 'Please enter your Complaint ID or Token ID (e.g., CMP-2026-0001 or BH2026001):');
            setFlowState('TRACK_ID');
          } else {
            addMessage('bot', 'Please select an option from the main menu.', true, ['Register Complaint', 'Track Complaint']);
          }
          break;

        // ----------------------------------------------------
        // PATH A: REGISTER COMPLAINT
        // ----------------------------------------------------
        case 'REGISTER_SERIAL':
          const serial = input.trim();
          if (!serial) {
            addMessage('bot', 'Please enter a valid Machine Serial Number (e.g., BH2026001):');
            break;
          }
          setSerialNumber(serial);
          addMessage('bot', '⏳ Fetching Customer & Machine Details and Repair History...');

          try {
            const res = await api.post('/chatbot/verify-machine', { serial_number: serial });
            const mData = res.data;
            setMachineInfo(mData);
            setCustomerDetails(mData.customer);
            setRepairHistory(mData.repair_history || []);

            if (mData.customer?.phone) {
              setPhoneNumber(mData.customer.phone);
            }
            if (mData.customer?.address) {
              setLocAddress(mData.customer.address);
            }

            // Display Customer + Machine Details & Previous Repair History Card
            const detailsCardUI = renderCustomerMachineDetailsCard(mData, mData.customer, mData.repair_history);
            addMessage('bot', '✅ Customer + Machine Details & Previous Repair History Retrieved:', false, [], detailsCardUI);

            addMessage('bot', 'Confirm / Change Details: Are these Customer & Machine details correct?', true, ['✅ Confirm Details', '✏️ Change / Update Details']);
            setFlowState('REGISTER_CONFIRM_DETAILS');
          } catch (err) {
            const errorMsg = extractErrorMessage(err, 'Machine not found. Please verify your Machine Serial Number and try again.');
            addMessage('bot', `❌ ${errorMsg}\n\nPlease enter a valid Machine Serial Number (e.g., BH2026001):`);
            setFlowState('REGISTER_SERIAL');
          }
          break;

        case 'REGISTER_CONFIRM_DETAILS':
          if (input === '✅ Confirm Details' || input === 'Confirm Details') {
            if (repairHistory && repairHistory.length > 0) {
              addMessage('bot', 'Is this complaint related to a previous repair problem or is it a new problem?', true, ['🔁 Same Problem (Recurring Issue)', '🆕 New Problem']);
              setFlowState('REGISTER_PROBLEM_RELATION');
            } else {
              setProblemRelation('New Problem');
              addMessage('bot', 'How would you like to report your machine issue?', true, ['📸 Upload Machine Image (AI Vision)', '📝 Select Predefined Issue', '📝+📸 Text + Image Upload']);
              setFlowState('REGISTER_METHOD_SELECTION');
            }
          } else if (input === '✏️ Change / Update Details' || input === 'Change / Update Details') {
            addMessage('bot', '📱 Please enter your updated 10-digit Contact Phone Number:');
            setFlowState('REGISTER_UPDATE_PHONE');
          } else {
            addMessage('bot', 'Please select an option to confirm or update details.', true, ['✅ Confirm Details', '✏️ Change / Update Details']);
          }
          break;

        case 'REGISTER_UPDATE_PHONE':
          const phoneInput = input.trim();
          const cleanPhone = phoneInput.replace(/\D/g, '');
          if (cleanPhone.length !== 10) {
            addMessage('bot', '❌ Invalid Mobile Number. Mobile number must contain exactly 10 digits.\n\nPlease enter a valid 10-digit Contact Phone Number (e.g. 9876543210):');
            break;
          }
          setPhoneNumber(cleanPhone);
          setCustomerDetails(prev => ({ ...(prev || {}), phone: cleanPhone }));
          addMessage('bot', '📮 Please enter your 6-digit Area Pincode (e.g., 641001 or 600001):');
          setFlowState('REGISTER_UPDATE_PINCODE');
          break;

        case 'REGISTER_UPDATE_PINCODE':
          const pincodeVal = input.trim();
          setLocPincode(pincodeVal);
          addMessage('bot', '📍 Please enter your Area / Locality (e.g., Gandhipuram, Guindy, Velachery):');
          setFlowState('REGISTER_UPDATE_AREA');
          break;

        case 'REGISTER_UPDATE_AREA':
          const areaVal = input.trim();
          setLocArea(areaVal);
          addMessage('bot', '🏠 Please enter your Street Name & Door / Flat No. (e.g., Door No. 12, Main Street):');
          setFlowState('REGISTER_UPDATE_STREET');
          break;

        case 'REGISTER_UPDATE_STREET':
          const streetVal = input.trim();
          setLocStreet(streetVal);

          const fullAddressText = `${streetVal}, ${locArea}, Chennai, Tamil Nadu${locPincode ? ` - ${locPincode}` : ''}, India`;
          setLocAddress(fullAddressText);

          const updatedCustomerObj = {
            ...(customerDetails || {}),
            name: customerDetails?.name || machineInfo?.customer?.name || 'Customer',
            company_name: 'Barani Hydraulics India Private Limited',
            phone: phoneNumber,
            address: fullAddressText,
            area: locArea,
            pincode: locPincode,
            city: 'Chennai',
            state: 'Tamil Nadu'
          };
          setCustomerDetails(updatedCustomerObj);

          // Update backend customer record in DB
          try {
            await api.post('/chatbot/update-customer', {
              serial_number: serialNumber,
              phone: phoneNumber,
              address: fullAddressText,
              area: locArea,
              pincode: locPincode
            });
          } catch (err) {
            console.warn('Backend customer update notice:', err);
          }

          addMessage('bot', '✅ Contact details updated successfully!');

          // Render updated card
          const updatedCardUI = renderCustomerMachineDetailsCard(machineInfo, updatedCustomerObj, repairHistory);
          addMessage('bot', '✅ Updated Customer & Machine Details:', false, [], updatedCardUI);

          if (repairHistory && repairHistory.length > 0) {
            addMessage('bot', 'Is this complaint related to a previous repair problem or is it a new problem?', true, ['🔁 Same Problem (Recurring Issue)', '🆕 New Problem']);
            setFlowState('REGISTER_PROBLEM_RELATION');
          } else {
            setProblemRelation('New Problem');
            addMessage('bot', 'How would you like to report your machine issue?', true, ['📸 Upload Machine Image (AI Vision)', '📝 Select Predefined Issue', '📝+📸 Text + Image Upload']);
            setFlowState('REGISTER_METHOD_SELECTION');
          }
          break;

        case 'REGISTER_PROBLEM_RELATION':
          if (input.includes('Same Problem')) {
            setProblemRelation('Same Problem');
            
            // Check for active complaint
            try {
              const dupRes = await api.get(`/chatbot/check-duplicate?serial_number=${serialNumber}`);
              if (dupRes.data.has_duplicate) {
                const activeCmp = dupRes.data;
                const existingMsg = `⚠️ An active complaint ticket is already open for this machine:\n\n• Ticket Token ID: ${activeCmp.existing_complaint_number}\n• Issue: ${activeCmp.issue || 'Service Request'}\n• Status: ${activeCmp.status}\n• Assigned Engineer: ${activeCmp.engineer_name || 'Engineer Assignment Pending'}\n• Scheduled Visit: ${activeCmp.scheduled_visit_date ? `${activeCmp.scheduled_visit_date} at ${activeCmp.scheduled_visit_time || '10:00 AM'}` : 'Schedule Pending'}\n\nWould you like to track this existing ticket, reschedule the appointment, or register a new request anyway?`;
                
                setTrackingId(activeCmp.existing_complaint_number);
                addMessage('bot', existingMsg, true, ['Track Existing Ticket', 'Reschedule Visit Slot', 'Register New Request']);
                setFlowState('ACTIVE_COMPLAINT_ACTION');
                break;
              }
            } catch (dErr) {
              console.warn('Duplicate check warning:', dErr);
            }

            addMessage('bot', '🔁 Same Problem Selected (Recurring Issue).\n\nHow would you like to report this problem?', true, ['📸 Upload Machine Image (AI Vision)', '📝 Select from Problem List', '📝+📸 Text + Image Upload']);
            setFlowState('REGISTER_METHOD_SELECTION');
          } else {
            setProblemRelation('New Problem');
            addMessage('bot', '🆕 New Problem Selected.\n\nHow would you like to report your machine problem?', true, ['📸 Upload Machine Image (AI Vision)', '📝 Select Predefined Issue', '📝+📸 Text + Image Upload']);
            setFlowState('REGISTER_METHOD_SELECTION');
          }
          break;

        case 'REGISTER_METHOD_SELECTION':
          if (input.includes('Text + Image') || input.includes('📝+📸')) {
            setFlowState('REGISTER_TEXT_AND_IMAGE');
            addMessage('bot', '📸+📝 Text & Image Analysis:\nPlease upload an image of the affected machine component and provide symptoms:', false, [], null, 'IMAGE_UPLOAD');
          } else if (input.includes('Upload Machine Image') || input.includes('📸') || input.includes('Image')) {
            setFlowState('REGISTER_IMAGE_UPLOAD');
            addMessage('bot', '📸 AI Multimodal Vision Analysis:\nPlease upload a photo or diagram of the affected machine component:', false, [], null, 'IMAGE_UPLOAD');
          } else {
            // Predefined / list selection
            let problemOptions = PREDEFINED_COMPLAINTS;
            if (repairHistory && repairHistory.length > 0) {
              const previousIssues = Array.from(new Set(repairHistory.map(r => r.issue)));
              problemOptions = [...previousIssues, ...PREDEFINED_COMPLAINTS];
            }
            addMessage('bot', 'Please select your machine problem from the list below:', true, problemOptions);
            setFlowState('REGISTER_TYPE');
          }
          break;


        case 'REGISTER_AI_CONFIRMATION':
          if (input.includes('Yes') || input.includes('Confirm') || input.includes('Proceed') || input.includes('✅')) {
            const deptEngineerUI = (
              <div className="dept-engineer-box">
                <div className="font-weight-bold text-dark mb-1">
                  🏭 Identified Department: <span className="text-cyan">{assignedDeptName || aiDetectedDept || 'Hydraulic Systems'}</span>
                </div>
                <div className="font-weight-bold text-dark">
                  👨‍🔧 Assigned Engineer: <span className="text-success">{assignedEngineerName || 'Assigned Specialist'}</span>
                </div>
                {assignmentReason && <div className="text-muted small mt-1">Note: {assignmentReason}</div>}
              </div>
            );
            addMessage('bot', '✅ AI Diagnosis & Engineer Assignment Confirmed!', false, [], deptEngineerUI);

            const slots = generateAvailableSlots();
            setAvailableSlots(slots);
            const slotLabels = slots.map(s => s.label);
            slotLabels.push('Custom Date & Time');

            addMessage('bot', '📅 Please select your preferred Service Visit Date & Time:', true, slotLabels);
            setFlowState('REGISTER_SERVICE_DATETIME');
          } else {
            addMessage('bot', 'No problem! Please select the issue from the list below or describe in detail:', true, PREDEFINED_COMPLAINTS);
            setFlowState('REGISTER_TYPE');
          }
          break;

        case 'ACTIVE_COMPLAINT_ACTION':
          if (input === 'Track Existing Ticket') {
            addMessage('bot', `Tracking active complaint ${trackingId}...`);
            processFlow(trackingId);
            setFlowState('TRACK_ID');
          } else if (input === 'Reschedule Visit Slot') {
            addMessage('bot', 'Please select a reason for rescheduling your service visit:', true, ['Emergency / Out of Station', 'Busy in Operations', 'Customer Unavailable', 'Other Reason']);
            setFlowState('SELECT_RESCHEDULE_REASON');
          } else {
            // Register New Request
            addMessage('bot', 'How would you like to report your machine issue?', true, ['📸 Upload Machine Image (AI Vision)', '📝 Select from Problem List', '📝+📸 Text + Image Upload']);
            setFlowState('REGISTER_METHOD_SELECTION');
          }
          break;


        case 'REGISTER_TYPE':
          if (input === 'Other Problem') {
            addMessage('bot', 'Please describe your problem in detail:');
            setFlowState('REGISTER_DESC');
          } else {
            setComplaintType(input);
            setDescription('');
            await performAnalysisAndAssignment(input, '');
          }
          break;

        case 'REGISTER_DESC':
          if (!isValidDescription(input)) {
            addMessage('bot', 'Please describe your issue clearly so that we can understand and assist you better.');
            break;
          }
          setComplaintType(input.trim());
          setDescription(input.trim());
          await performAnalysisAndAssignment(input.trim(), input.trim());
          break;

        case 'REGISTER_SERVICE_DATETIME':
          let selectedSlotObj = null;
          if (input === 'Custom Date & Time') {
            addMessage('bot', 'Please enter your preferred Date and Time (e.g., 2026-08-20 10:00 AM):');
            setFlowState('REGISTER_CUSTOM_SLOT');
            break;
          } else {
            selectedSlotObj = availableSlots.find(s => s.label === input || input.includes(s.displayDate));
            if (selectedSlotObj) {
              setSelectedSlot(selectedSlotObj);
              setScheduledVisitDate(selectedSlotObj.dateStr);
              setScheduledVisitTime(selectedSlotObj.displayTime);
            } else {
              setScheduledVisitDate(input);
              setScheduledVisitTime('10:00 AM');
            }
          }

          // Show Final Customer Confirmation Summary
          const customerSummaryName = customerDetails?.name || machineInfo?.customer?.name || 'Customer';
          const finalSummaryMsg = `📋 Customer Confirmation & Complaint Summary\n\n• Machine Serial: ${serialNumber}\n• Customer: ${customerSummaryName}\n• Problem Relation: ${problemRelation || 'New Problem'}\n• Issue Selected: ${complaintType}\n• Identified Department: ${assignedDeptName}\n• Assigned Engineer: ${assignedEngineerName || 'Engineer Assigned'}\n• Service Visit Date & Time: ${selectedSlotObj ? `${selectedSlotObj.displayDate} at ${selectedSlotObj.displayTime}` : input}\n\nWould you like to confirm and schedule this service visit?`;

          addMessage('bot', finalSummaryMsg, true, ['✅ Confirm Visit & Schedule', '✏️ Modify Details']);
          setFlowState('REGISTER_CONFIRM_FINAL');
          break;

        case 'REGISTER_CUSTOM_SLOT':
          const customSlotText = input.trim();
          setScheduledVisitDate(customSlotText);
          setScheduledVisitTime('10:00 AM');

          const customSummaryMsg = `📋 Customer Confirmation & Complaint Summary\n\n• Machine Serial: ${serialNumber}\n• Issue Selected: ${complaintType}\n• Department: ${assignedDeptName}\n• Assigned Engineer: ${assignedEngineerName || 'Engineer Assigned'}\n• Custom Visit Slot: ${customSlotText}\n\nWould you like to confirm and schedule this service visit?`;

          addMessage('bot', customSummaryMsg, true, ['✅ Confirm Visit & Schedule', '✏️ Modify Details']);
          setFlowState('REGISTER_CONFIRM_FINAL');
          break;

        case 'REGISTER_CONFIRM_FINAL':
          if (input === '✅ Confirm Visit & Schedule' || input === 'Confirm Visit & Schedule') {
            addMessage('bot', '⏳ Finalizing Complaint Ticket & Visit Schedule in Database...');
            try {
              const reqData = {
                serial_number: serialNumber,
                complaint_type: complaintType,
                description: description || complaintType,
                department_id: assignedDeptId,
                engineer_id: assignedEngineerId,
                status: 'Visit Scheduled',
                assignment_reason: assignmentReason,
                matching_skills: matchingSkills,
                ai_confidence_score: String(confidenceScore || 'High'),
                image_reference: imageReference || undefined,
                ai_detected_problem: aiDetectedProblem || undefined,
                ai_detected_department: aiDetectedDept || assignedDeptName || undefined,
                ai_severity: aiSeverity || undefined,
                ai_confidence: aiConfidence || undefined,
                ai_analysis_summary: aiAnalysisSummary || undefined,
                phone: phoneNumber || '9876543210',
                location: locAddress || 'Chennai, Tamil Nadu',
                full_address: locAddress || 'Chennai, Tamil Nadu'
              };

              const res = await api.post('/chatbot/register-complaint', reqData);

              if (res.data.success) {
                const cmpId = res.data.complaint_number;
                setTrackingId(cmpId);

                // Now save schedule visit if date exists
                if (scheduledVisitDate) {
                  try {
                    await api.post('/chatbot/schedule-visit', {
                      complaint_number: cmpId,
                      visit_date: scheduledVisitDate,
                      visit_time: scheduledVisitTime || '10:00 AM'
                    });
                  } catch (sErr) {
                    console.warn('Visit schedule warning:', sErr);
                  }
                }

                const successMsg = `🎉 Visit Scheduled Successfully!\n\nTicket Token ID: ${cmpId}\nDepartment Identified: ${res.data.department_name || assignedDeptName}\nAssigned Engineer: ${res.data.assigned_engineer || assignedEngineerName || 'Assigned Specialist'}\nScheduled Date & Time: ${scheduledVisitDate || 'Tomorrow'} at ${scheduledVisitTime || '10:00 AM'}`;

                addMessage('bot', successMsg);

                // Ask Customer Available? Check
                addMessage('bot', `Customer Available Check:\nAre you available for this scheduled service visit date and time (${scheduledVisitDate || 'Tomorrow'} at ${scheduledVisitTime || '10:00 AM'})?`, true, ['YES (Keep Schedule)', 'NO (Reschedule)']);
                setFlowState('REGISTER_AVAILABILITY_CHECK');
              } else {
                addMessage('bot', '❌ Registration failed. Please try again.');
                resetToMainMenu();
              }
            } catch (err) {
              const errorDetail = extractErrorMessage(err, 'Failed to save complaint. Please try again.');
              addMessage('bot', `❌ ${errorDetail}`);
              resetToMainMenu();
            }
          } else {
            addMessage('bot', 'Let\'s modify your problem selection:', true, PREDEFINED_COMPLAINTS);
            setFlowState('REGISTER_TYPE');
          }
          break;

        case 'REGISTER_AVAILABILITY_CHECK':
        case 'TRACK_AVAILABILITY_CHECK':
          if (input === 'YES (Keep Schedule)' || input === 'YES' || input === 'Keep Schedule') {
            addMessage('bot', '👍 Great! Your appointment schedule is kept active and confirmed.\n\nEngineer ' + (assignedEngineerName || 'Assigned Specialist') + ' will visit your service location as scheduled.');
            
            const timelineUI = renderLifecycleTimeline("Visit Scheduled");
            addMessage('bot', '📊 Service Visit Lifecycle Status:', false, [], timelineUI);

            setTimeout(() => resetToMainMenu(), 4000);
          } else if (input.includes('NO') || input.includes('Reschedule') || input.includes('Change Date')) {
            addMessage('bot', 'Please select a reason for rescheduling your service visit:', true, ['Emergency / Out of Station', 'Busy in Operations', 'Customer Unavailable', 'Other Reason']);
            setFlowState('SELECT_RESCHEDULE_REASON');
          } else {
            resetToMainMenu();
          }
          break;

        case 'SELECT_RESCHEDULE_REASON':
          setRescheduleReason(input);
          const slots = generateAvailableSlots();
          setAvailableSlots(slots);
          const slotLabels = slots.map(s => s.label);
          slotLabels.push('Custom Date & Time');

          addMessage('bot', `Reason recorded: "${input}".\n\nPlease select a new available Service Visit slot:`, true, slotLabels);
          setFlowState('SCHEDULING_SELECT_SLOT');
          break;

        case 'SCHEDULING_SELECT_SLOT':
          if (input === 'Custom Date & Time') {
            addMessage('bot', 'Please enter your preferred Date and Time (e.g. 2026-08-20 10:00 AM):');
            setFlowState('SCHEDULING_CUSTOM_INPUT');
          } else {
            const matchedSlot = availableSlots.find(s => s.label === input || input.includes(s.displayDate));
            if (matchedSlot) {
              await confirmVisitSchedule(trackingId, matchedSlot.dateStr, matchedSlot.displayTime, matchedSlot.displayDate, rescheduleReason);
            } else {
              await confirmVisitSchedule(trackingId, input, '10:00 AM', input, rescheduleReason);
            }
          }
          break;

        case 'SCHEDULING_CUSTOM_INPUT':
          const custVal = input.trim();
          if (!custVal) {
            addMessage('bot', 'Please enter a valid Date and Time:');
            break;
          }
          await confirmVisitSchedule(trackingId, custVal, '10:00 AM', custVal, rescheduleReason);
          break;

        // ----------------------------------------------------
        // PATH B: TRACK COMPLAINT
        // ----------------------------------------------------
        case 'TRACK_ID':
          const trackQuery = input.trim();
          if (!trackQuery) {
            addMessage('bot', 'Please enter a valid Complaint ID or Token ID (e.g., CMP-2026-0001):');
            break;
          }

          try {
            const res = await api.get(`/complaints/track/${trackQuery}`);
            const data = res.data;
            setTrackedComplaint(data);
            setTrackingId(data.complaint_number);
            setAssignedEngineerName(data.engineer?.name || 'Assigned Specialist');

            const dateStr = data.scheduled_visit_date ? String(data.scheduled_visit_date) : 'Visit Date Set';
            const timeStr = data.scheduled_visit_time ? String(data.scheduled_visit_time) : '10:00 AM';
            const engContact = data.engineer?.phone ? ` (Ph: ${data.engineer.phone})` : '';

            let statusTimeline = `📋 Complaint Details:\n• Complaint ID: ${data.complaint_number}\n• Machine Serial: ${data.machine?.serial_number || 'N/A'}\n• Customer: ${data.customer?.name || 'Valued Client'}\n• Problem: ${data.complaint_type}\n• Status: ${data.status}\n\n👨‍🔧 Engineer + Date + Time:\n• Assigned Engineer: ${data.engineer?.name || 'Assigned Specialist'}${engContact}\n• Scheduled Visit: ${dateStr} at ${timeStr}`;

            if (data.image_reference || data.ai_detected_problem) {
              statusTimeline += `\n\n🔬 Detection Mode: AI Multimodal Image Analysis\n• AI Diagnostic Problem: ${data.ai_detected_problem || data.complaint_type}\n• AI Severity: ${data.ai_severity || 'Medium'}\n• AI Confidence: ${data.ai_confidence || 'High'}`;
            }

            let trackingCustomUI = null;
            if (data.image_reference) {
              const backendBase = import.meta.env.VITE_API_URL?.replace('/api', '') || 'http://localhost:8000';
              const fullImgUrl = data.image_reference.startsWith('http') ? data.image_reference : `${backendBase}${data.image_reference}`;
              trackingCustomUI = (
                <div className="tracking-image-card mt-3">
                  <div className="d-flex align-items-center gap-2 mb-2">
                    <Camera size={16} className="text-cyan" />
                    <span className="font-weight-bold heading-dark small">Uploaded Machine Inspection Image</span>
                  </div>
                  <div className="d-flex gap-3 align-items-center">
                    <img 
                      src={fullImgUrl} 
                      alt="Machine Inspection" 
                      className="tracking-image-thumb"
                      onError={(e) => { e.target.style.display = 'none'; }} 
                    />
                    <div className="small text-secondary">
                      <div><strong className="text-cyan">Diagnostic Mode:</strong> AI Vision</div>
                      <div><strong>Department:</strong> {data.department?.name || data.ai_detected_department || 'Assigned'}</div>
                      {data.ai_analysis_summary && <div className="text-muted mt-1 text-xs">{data.ai_analysis_summary.substring(0, 100)}...</div>}
                    </div>
                  </div>
                </div>
              );
            }

            addMessage('bot', statusTimeline, false, [], trackingCustomUI);

            // Render Lifecycle timeline
            const timelineUI = renderLifecycleTimeline(data.status);
            addMessage('bot', '📊 Service Lifecycle Progress:', false, [], timelineUI);

            if (data.status === 'Completed') {
              addMessage('bot', `🎉 Your complaint service visit has been completed!\nWork Done: ${data.work_done || 'Resolved'}\n\nPlease rate our service feedback:`, true, ['1 Star', '2 Stars', '3 Stars', '4 Stars', '5 Stars']);
              setFlowState('GIVE_FEEDBACK');
            } else if (['Visit Scheduled', 'Accepted', 'Assigned', 'Rescheduled'].includes(data.status)) {
              // Customer Available? Check
              addMessage('bot', `Customer Available Check:\nAre you available for your scheduled service visit on ${dateStr} at ${timeStr} with Engineer ${data.engineer?.name || 'Assigned Specialist'}?`, true, ['YES (Keep Schedule)', 'NO (Change Date / Reschedule)']);
              setFlowState('TRACK_AVAILABILITY_CHECK');
            } else {
              setTimeout(() => resetToMainMenu(), 4000);
            }

          } catch (err) {
            addMessage('bot', '❌ Complaint ticket not found. Please check your Complaint ID or Serial Number.');
            resetToMainMenu();
          }
          break;

        case 'GIVE_FEEDBACK':
          const ratingMap = { '1 Star': 1, '2 Stars': 2, '3 Stars': 3, '4 Stars': 4, '5 Stars': 5 };
          const ratingVal = ratingMap[input] || 5;
          try {
            await api.post(`/complaints/${trackingId}/feedback`, { rating: ratingVal, comment: 'Submitted via Chatbot' });
            addMessage('bot', `✅ Thank you for your feedback! Your complaint ${trackingId} is now Closed. Status updated.`);
            setTimeout(() => resetToMainMenu(), 3000);
          } catch (err) {
            const errorMsg = extractErrorMessage(err, 'Failed to submit feedback. Please try again.');
            addMessage('bot', `❌ ${errorMsg}`);
            setTimeout(() => resetToMainMenu(), 4000);
          }
          break;

        default:
          resetToMainMenu();
      }
    } catch (error) {
      console.error(error);
      addMessage('bot', 'An error occurred. Please try again.');
      resetToMainMenu();
    }
  };

  return (
    <div className="portal-page-wrapper">
      {/* Top Navbar */}
      <nav className="navbar navbar-expand-lg portal-navbar sticky-top">
        <div className="container-fluid px-3 px-md-4">
          <Link to="/" className="navbar-brand d-flex align-items-center mb-0">
            <ArrowLeft size={16} className="text-cyan mr-2 hover-icon" />
            <div className="portal-brand-badge mr-2">
              <Wrench size={16} />
            </div>
            <div>
              <span className="text-white font-weight-bold" style={{ fontSize: '1rem' }}>BARANI HYDRAULICS</span>
              <span className="d-block text-amber small" style={{ fontSize: '0.725rem', letterSpacing: '0.5px' }}>CUSTOMER SERVICE PORTAL</span>
            </div>
          </Link>

          <div className="d-flex align-items-center gap-3">
            <div className="portal-status-pill d-none d-md-flex">
              <span className="pulse-dot mr-2"></span>
              <span className="small text-light font-weight-medium" style={{ fontSize: '0.825rem' }}>AI Service Assistant Active</span>
            </div>
            <button onClick={resetToMainMenu} className="btn btn-obsidian-outline btn-sm d-flex align-items-center gap-1" style={{ padding: '6px 14px', fontSize: '0.85rem' }}>
              <RefreshCw size={14} />
              <span>Reset Assistant</span>
            </button>
          </div>
        </div>
      </nav>

      {/* Main Portal Web Layout */}
      <div className="portal-body-container">
        <div className="row g-3 h-100 w-100 m-0">
          
          {/* Left Panel: Unified Portal Sidebar */}
          <div className="col-lg-4 col-xl-3 h-100 p-0 pr-lg-2">
            <div className="portal-sidebar-card">
              {/* Top Section: Header & Quick Actions */}
              <div>
                <div className="d-flex align-items-center gap-2 mb-2">
                  <div className="sidebar-icon-wrap">
                    <ShieldCheck size={18} className="text-cyan" />
                  </div>
                  <div>
                    <h6 className="heading-dark font-weight-bold mb-0" style={{ fontSize: '0.95rem' }}>Service Assistant</h6>
                    <small className="text-muted" style={{ fontSize: '0.775rem' }}>Machinery Help Desk</small>
                  </div>
                </div>
                <p className="text-secondary mb-3" style={{ fontSize: '0.825rem', lineHeight: '1.45' }}>
                  Register complaints, track engineer visits, and schedule maintenance.
                </p>

                <div className="quick-actions-list">
                  <button 
                    onClick={() => {
                      addMessage('user', 'Register Complaint');
                      processFlow('Register Complaint');
                    }} 
                    className="quick-action-item"
                  >
                    <div className="action-icon-pill bg-cyan-subtle text-cyan">
                      <FileText size={16} />
                    </div>
                    <div className="text-left flex-grow-1">
                      <div className="font-weight-bold heading-dark" style={{ fontSize: '0.875rem' }}>Register Complaint</div>
                      <div className="text-muted" style={{ fontSize: '0.75rem' }}>Machine Serial & History</div>
                    </div>
                  </button>

                  <button 
                    onClick={() => {
                      addMessage('user', 'Track Complaint');
                      processFlow('Track Complaint');
                    }} 
                    className="quick-action-item"
                  >
                    <div className="action-icon-pill bg-amber-subtle text-amber">
                      <Wrench size={16} />
                    </div>
                    <div className="text-left flex-grow-1">
                      <div className="font-weight-bold heading-dark" style={{ fontSize: '0.875rem' }}>Track Complaint</div>
                      <div className="text-muted" style={{ fontSize: '0.75rem' }}>Token ID & Engineer Date</div>
                    </div>
                  </button>
                </div>
              </div>

              {/* Middle Section: Demo Machine Serials */}
              <div className="sidebar-section-box">
                <div className="d-flex align-items-center justify-content-between mb-2">
                  <span className="font-weight-bold text-dark" style={{ fontSize: '0.825rem' }}>Demo Machine Serials</span>
                  <span className="text-muted" style={{ fontSize: '0.725rem' }}>Click to fill</span>
                </div>
                <div className="d-flex flex-wrap gap-2">
                  <span className="serial-badge" onClick={() => setInputText('BH2026001')}>BH2026001</span>
                  <span className="serial-badge" onClick={() => setInputText('BH2026002')}>BH2026002</span>
                  <span className="serial-badge" onClick={() => setInputText('BH2026003')}>BH2026003</span>
                </div>
              </div>

              {/* Bottom Section: Emergency Support Helpline */}
              <div className="emergency-support-box">
                <div className="d-flex align-items-center gap-2 mb-1">
                  <PhoneCall size={15} className="text-amber" />
                  <span className="font-weight-bold text-dark" style={{ fontSize: '0.825rem' }}>Emergency Support Line</span>
                </div>
                <div className="text-amber font-weight-bold" style={{ fontSize: '0.95rem', letterSpacing: '0.3px' }}>
                  +91 (0422) 268-9000
                </div>
                <small className="text-muted d-block" style={{ fontSize: '0.725rem' }}>Toll Free Industrial Support Desk</small>
              </div>

            </div>
          </div>

          {/* Right Main Panel: Interactive Portal Assistant Console */}
          <div className="col-lg-8 col-xl-9 h-100 p-0 pl-lg-2">
            <div className="card portal-console-card">
              <div className="portal-console-header d-flex align-items-center justify-content-between">
                <div className="d-flex align-items-center">
                  <div className="console-bot-icon mr-3">
                    <Bot size={18} />
                  </div>
                  <div>
                    <h6 className="heading-dark font-weight-bold mb-0" style={{ fontSize: '0.95rem' }}>Barani Service Portal Assistant</h6>
                    <small className="text-muted" style={{ fontSize: '0.775rem' }}>Interactive Troubleshooting & Ticket Generator</small>
                  </div>
                </div>
                <div className="console-mode-badge">
                  <span className="badge badge-status badge-new" style={{ fontSize: '0.75rem' }}>{flowState}</span>
                </div>
              </div>

              {/* Messages Body Area */}
              <div className="portal-console-body">
                {messages.map((msg, index) => (
                  <div key={index} className={`portal-msg-row ${msg.sender}`}>
                    {msg.sender === 'bot' && (
                      <div className="portal-avatar bot">
                        <Bot size={18} />
                      </div>
                    )}
                    <div className={`portal-msg-card ${msg.sender}`}>
                      {msg.text && <div className="msg-content">{msg.text}</div>}
                      {msg.uiType === 'IMAGE_UPLOAD' ? renderImageUploadCard() : msg.customUI}

                      {msg.isOptions && (
                        <div className="portal-options-grid mt-3">
                          {msg.options.map((opt, i) => (
                            <button 
                              key={i} 
                              onClick={() => handleOptionClick(opt)} 
                              className="portal-option-pill"
                              disabled={index !== messages.length - 1}
                            >
                              {opt}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                    {msg.sender === 'user' && (
                      <div className="portal-avatar user">
                        <User size={18} />
                      </div>
                    )}
                  </div>
                ))}
                <div ref={messagesEndRef} />
              </div>

              {/* Console Input Footer */}
              <div className="portal-console-footer">
                <form onSubmit={handleSend} className="d-flex w-100 gap-2 align-items-center">
                  {['REGISTER_IMAGE_UPLOAD', 'REGISTER_TEXT_AND_IMAGE', 'REGISTER_TYPE'].includes(flowState) && (
                    <label 
                      htmlFor="machine-inspection-file-input" 
                      className="btn btn-obsidian-outline d-flex align-items-center justify-content-center mb-0 px-3" 
                      style={{ cursor: 'pointer', height: '42px' }} 
                      title="Upload/Select Machine Photo"
                    >
                      <Camera size={18} className="text-cyan" />
                    </label>
                  )}
                  <input 
                    type="text" 
                    className="form-control form-control-obsidian flex-grow-1" 
                    placeholder="Type machine serial number, problem description, or answer here..." 
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    disabled={flowState === 'GIVE_FEEDBACK'}
                  />
                  <button type="submit" className="btn btn-obsidian-primary d-flex align-items-center gap-2">
                    <span>Send</span>
                    <Send size={16} />
                  </button>
                </form>
              </div>


            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default Chatbot;
