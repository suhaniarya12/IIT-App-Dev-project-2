import { login } from "./auth/login.js";
import { register } from "./auth/register.js";
import { searchDoctors, loadUpcoming, loadHistory, bookAppointment, cancelAppointment, rescheduleAppointment, updateProfile, exportHistory } from "./patient/patient.js";
import { addDoctor, loadDoctors, deleteDoctor, addDepartment, loadDepartments, searchPatients, searchDoctorsAdmin, blacklistUser, updateDoctor, updatePatient, filterAppointments, searchAppointments, loadAdminAppointments, toggleBlacklist, deletePatient } from "./admin/admin.js";
import { loadAppointments, loadDashboard, loadPatients, updateAppointment, addTreatment, loadAvailability, toggleSlot } from "./doctor/doctor.js";

const app = Vue.createApp({
  delimiters: ['[[', ']]'],

  data() {
    return {
      page: "login",

      upcoming: [],
      history: [],

      username: "",
      password: "",
      fullName: "",
      dob: "",
      gender: "",
      phone: "",

      newDepartment: "",
      departments: [],
      selectedDepartment: "",

      selectedDept: "",
      selectedDoctor: null,
      availability: [],
      selectedDate: "",
      selectedSlot: "",
      availableTimes: [],
      selectedTime: "",

      searchDoctor: "",
      searchPatient: "",
      search:"",

      doctors: [],
      appointments: [],

      newDoctorName: "",
      newDoctorSpec: "",
      newDoctorPassword: "",
      allDoctors: [],

      patients: [],
      availabilityData: [],
      searchQuery: "",
      patientHistory: [],
      showHistory: false,

      stats: {
        doctors: 0,
        patients: 0,
        appointments: 0
      }
    }
  },

  methods: {
    loadDashboard() { loadDashboard(this); },
    loadPatients() { loadPatients(this); },
    updateAppointment(a) { updateAppointment(this, a); },
    addTreatment(a) { addTreatment(this, a); },
    loadAvailability() { loadAvailability(this); },
    toggleSlot(day, slot, isAvailable) { toggleSlot(this, day, slot, isAvailable); },
    loadAdminAppointments() { loadAdminAppointments(this); },

    login() { login(this); },
    register() { register(this); },
    updatePatient(p) { updatePatient(this, p); },
    filterAppointments(type) { filterAppointments(this, type); },

    searchDoctors() { searchDoctors(this); },
    loadUpcoming() { loadUpcoming(this); },
    loadHistory() { loadHistory(this); },
    bookAppointment(d) { bookAppointment(this, d); },
    cancelAppointment(id) { cancelAppointment(this, id); },
    rescheduleAppointment(a) { rescheduleAppointment(this, a); },
    updateProfile() { updateProfile(this); },
    exportHistory() { exportHistory(); },
    searchAppointments() { searchAppointments(this); },
    toggleBlacklist(d) { toggleBlacklist(this, d); },

    selectDoctor(d) {
      this.selectedDoctor = d;
      this.selectedSlot = "";
      this.availableTimes = [];
      this.selectedTime = "";

      fetch(`http://127.0.0.1:5000/doctor/availability?doctor_id=${d.doctor_id}`, {
        headers: {
          Authorization: "Bearer " + localStorage.getItem("token")
        }
      })
      .then(res => res.json())
      .then(data => {
        this.availability = data;
      });
    },

    selectSlot(day, slot) {
      this.selectedDate = day.date;
      this.selectedSlot = slot;

      const [start, end] = slot.split("-");
      let times = [];
      let current = start;

      while (current < end) {
        times.push(current);

        let [h, m] = current.split(":").map(Number);
        m += 30;
        if (m === 60) {
          h += 1;
          m = 0;
        }

        current = `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}`;
      }

      fetch(`http://127.0.0.1:5000/doctor/booked-slots?doctor_id=${this.selectedDoctor.doctor_id}&date=${this.selectedDate}`, {
        headers: {
          Authorization: "Bearer " + localStorage.getItem("token")
        }
      })
      .then(res => res.json())
      .then(bookedTimes => {
        const normalizedBooked = bookedTimes.map(t => t.slice(0,5));
        this.availableTimes = times.filter(t => !normalizedBooked.includes(t));
      });
    },

    confirmBooking() {
      fetch("http://127.0.0.1:5000/patient/book-appointment", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + localStorage.getItem("token")
        },
        body: JSON.stringify({
          doctor_id: this.selectedDoctor.doctor_id,
          date: this.selectedDate,
          time: this.selectedTime
        })
      })
      .then(async res => {
        const data = await res.json();
        if (!res.ok) {
          alert(data.message);
          return;
        }

        this.selectedDoctor = null;
        this.availableTimes = [];
        this.selectedTime = "";
        this.loadUpcoming();
      });
    },

    loadAppointments() { loadAppointments(this); },

    blacklistUser(id) {blacklistUser(this, id);},
    updateDoctor(d) {updateDoctor(this, d);},

    addDoctor() { addDoctor(this); },
    loadDoctors() { loadDoctors(this); },
    addDepartment() { addDepartment(this); },
    loadDepartments() { loadDepartments(this); },

    deleteDoctor(id) { deleteDoctor(this, id); },
    deletePatient(id) { deletePatient(this, id); },

    searchDoctorsAdmin() { searchDoctorsAdmin(this); },
    searchPatients() { searchPatients(this); },

    viewPatientHistory(id) {
      fetch(`http://127.0.0.1:5000/doctor/patient-history/${id}`, {
        headers: {
          "Authorization": "Bearer " + localStorage.getItem("token")
        }
      })
      .then(res => res.json())
      .then(data => {
        this.patientHistory = data;
        this.showHistory = true;
      });
    },

    loadStats() {
      fetch("http://127.0.0.1:5000/admin/dashboard", {
        headers: {
          "Authorization": "Bearer " + localStorage.getItem("token")
        }
      })
      .then(res => res.json())
      .then(data => {
        this.stats = data;
      });
    },

    logout() {
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      this.page = "login";
    }
  },

  mounted() {
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");

    if (token && role) {
      this.page = role;

      if (role === "admin") {
        this.loadDoctors();
        this.loadStats();
        this.loadDepartments();
      }

      if (role === "doctor") {
        this.loadDashboard();
        this.loadPatients();
        this.loadAvailability();
      }

      if (role === "patient") {
        this.loadUpcoming();
        this.loadHistory();
        this.loadDepartments();
      }
    }
  },

  watch: {
    page(newPage) {
      if (newPage === "admin") {
        this.loadDoctors();
        this.loadStats();
        this.loadDepartments();
      }

      if (newPage === "doctor") {
        this.loadDashboard();
        this.loadPatients();
        this.loadAvailability();
      }

      if (newPage === "patient") {
        this.loadUpcoming();
        this.loadHistory();
        this.loadDepartments();
      }
    }
  }
});

app.mount("#app");