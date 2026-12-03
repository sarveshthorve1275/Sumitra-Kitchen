import axios from "axios";
export const API=`${process.env.REACT_APP_BACKEND_URL}/api`;
export const api=axios.create({baseURL:API});
export const authHeaders=async(getToken)=>({Authorization:`Bearer ${await getToken()}`});
export const money=value=>new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0}).format(value||0);
export const errorMessage=(error,fallback="Something went wrong")=>{const detail=error?.response?.data?.detail;if(typeof detail==="string")return detail;if(Array.isArray(detail))return detail.map(x=>x?.msg||String(x)).join(". ");return fallback};