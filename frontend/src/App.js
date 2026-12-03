import "@/App.css";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useEffect } from "react";
import { Show, SignIn, SignUp } from "@clerk/react";
import { Toaster } from "@/components/ui/sonner";
import ClerkAuthProvider from "@/components/auth/ClerkAuthProvider";
import { CartProvider } from "@/context/CartContext";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import HomePage from "@/pages/HomePage";
import MenuPage from "@/pages/MenuPage";
import CartPage from "@/pages/CartPage";
import CheckoutPage from "@/pages/CheckoutPage";
import OrderSuccessPage from "@/pages/OrderSuccessPage";
import TrackOrderPage from "@/pages/TrackOrderPage";
import AdminPage from "@/pages/AdminPage";

const AuthShell = ({ mode }) => <main className="auth-shell" data-testid={`${mode}-page`}><div className="auth-brand"><span>SUMITRA HOTEL</span><h1>घरच्या चवीचा<br/>अस्सल स्वाद!</h1><p>Secure access for our kitchen team.</p></div><div className="auth-form">{mode === "sign-in" ? <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp /> : <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />}</div></main>;
const SiteLayout = ({ children }) => <><Header/><main>{children}</main><Footer/></>;
function ScrollManager(){const{pathname,hash}=useLocation();useEffect(()=>{if(hash){setTimeout(()=>document.querySelector(hash)?.scrollIntoView(),0)}else window.scrollTo({top:0,left:0,behavior:"instant"})},[pathname,hash]);return null}
function AppRoutes(){return <CartProvider><ScrollManager/><Routes>
  <Route path="/" element={<SiteLayout><HomePage/></SiteLayout>}/>
  <Route path="/menu" element={<SiteLayout><MenuPage/></SiteLayout>}/>
  <Route path="/cart" element={<SiteLayout><CartPage/></SiteLayout>}/>
  <Route path="/checkout" element={<SiteLayout><CheckoutPage/></SiteLayout>}/>
  <Route path="/order-success/:orderNumber" element={<SiteLayout><OrderSuccessPage/></SiteLayout>}/>
  <Route path="/track" element={<SiteLayout><TrackOrderPage/></SiteLayout>}/>
  <Route path="/sign-in/*" element={<AuthShell mode="sign-in"/>}/><Route path="/sign-up/*" element={<AuthShell mode="sign-up"/>}/>
  <Route path="/admin" element={<><Show when="signed-in"><AdminPage/></Show><Show when="signed-out"><Navigate to="/sign-in" replace/></Show></>}/>
  <Route path="*" element={<Navigate to="/" replace/>}/>
</Routes><Toaster richColors position="top-right"/></CartProvider>}
export default function App(){return <BrowserRouter><ClerkAuthProvider><AppRoutes/></ClerkAuthProvider></BrowserRouter>}