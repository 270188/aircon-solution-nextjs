import { Suspense, lazy, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';

import { Effects } from './layout/Effects';
import { Footer } from './layout/Footer';
import { Header } from './layout/Header';
import { Preloader } from './layout/Preloader';
import { Toasts } from './layout/Toasts';
import { servicePages } from './core/site.data';
import { HomePage } from './pages/HomePage';
import { useGlobalEffects } from './shared/effects';
import { applySeo } from './shared/seo';

// Las páginas internas se cargan solo cuando se visitan.
const TrackingPage = lazy(() => import('./pages/TrackingPage').then((m) => ({ default: m.TrackingPage })));
const PrivacyPage = lazy(() => import('./pages/PrivacyPage').then((m) => ({ default: m.PrivacyPage })));
const AdminPage = lazy(() => import('./pages/AdminPage').then((m) => ({ default: m.AdminPage })));
const ServicePage = lazy(() => import('./pages/ServicePage').then((m) => ({ default: m.ServicePage })));
const NotFoundPage = lazy(() => import('./pages/NotFoundPage').then((m) => ({ default: m.NotFoundPage })));

/** SEO de cada página (título, descripción, canónica) y vuelta arriba al cambiar de página. */
function useRouteChanges(): void {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    applySeo(pathname);
    if (!hash) scrollTo({ top: 0 });
  }, [pathname, hash]);
}

/** En panel.airconsolutionsac.com solo se muestra el panel (agenda, reservas, clientes), sin la página pública. */
const IS_PANEL = typeof location !== 'undefined' && location.hostname.startsWith('panel.');

function PanelApp() {
  useEffect(() => {
    document.title = 'Agenda AIRCON | AIRCONSOLUTION SERVICES SAC';
    document.body.classList.add('panel-mode');
  }, []);
  return (
    <>
      <main id="contenido" tabIndex={-1}>
        <Suspense fallback={<div style={{ minHeight: '80vh' }} />}>
          <AdminPage />
        </Suspense>
      </main>
      <Toasts />
    </>
  );
}

export function App() {
  return IS_PANEL ? <PanelApp /> : <SiteApp />;
}

function SiteApp() {
  useGlobalEffects();
  useRouteChanges();

  return (
    <>
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <Preloader />
      <Header />
      <main id="contenido" tabIndex={-1}>
        <Suspense fallback={<div style={{ minHeight: '80vh' }} />}>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/seguimiento" element={<TrackingPage />} />
            <Route path="/privacidad" element={<PrivacyPage />} />
            <Route path="/admin" element={<AdminPage />} />
            {servicePages.map((p) => (
              <Route key={p.slug} path={`/${p.slug}`} element={<ServicePage page={p} />} />
            ))}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </Suspense>
      </main>
      <Footer />
      <Effects />
      <Toasts />
    </>
  );
}
