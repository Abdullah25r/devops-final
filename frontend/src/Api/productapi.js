import axios from "axios";

// Empty by default: the browser requests /api through the same Nginx origin.
// React environment variables are compiled into the frontend image at build time.
export const baseURL = (process.env.REACT_APP_API_URL || "").replace(/\/$/, "");
axios.defaults.withCredentials = true;
