"use client"

import { useState } from "react"
import Link from "next/link"
import Logo from "../ui/Logo"
import LanguageSwitcher from "./LanguageSwitcher"
import { useLocale } from "../i18n/LocaleProvider"
import { useSavedJobs } from "../../lib/savedJobs"
import { localePath } from "../../lib/i18n"

const COPY = {
  hr: {
    closeMenu: "Zatvori meni",
    openMenu: "Otvori meni",
    jobs: "Poslovi",
    student: "Studentski poslovi",
    smartSearch: "Pretraga po CV-u",
    about: "O nama",
    analytics: "Analitika",
    saved: "Spremljeno",
  },
  en: {
    closeMenu: "Close menu",
    openMenu: "Open menu",
    jobs: "Jobs",
    student: "Student jobs",
    smartSearch: "CV search",
    about: "About",
    analytics: "Analytics",
    saved: "Saved",
  },
}

/** `showBlog`: only link the blog once it has a published post. */
export default function Header({ showBlog = false }: { showBlog?: boolean }) {
  const locale = useLocale()
  const t = COPY[locale]
  const href = (path: string) => localePath(locale, path)
  const [open, setOpen] = useState(false)
  const close = () => setOpen(false)
  // Only shown once something is saved, so the nav stays short for everyone else.
  const savedCount = useSavedJobs().length

  return (
    <header className="site-nav">
      <div className="container site-nav__inner">
        <Link href={href("/")} className="site-nav__brand" onClick={close}>
          <Logo />
        </Link>

        <nav className={`site-nav__links ${open ? "site-nav__links--open" : ""}`}>
          <Link href={href("/jobs")} onClick={close}>
            {t.jobs}
          </Link>
          <Link href={href("/studentski-poslovi")} onClick={close}>
            {t.student}
          </Link>
          <Link href={href("/o-nama")} onClick={close}>
            {t.about}
          </Link>
          <Link href={href("/analitika")} onClick={close}>
            {t.analytics}
          </Link>
          {showBlog ? (
            <Link href={href("/blog")} onClick={close}>
              Blog
            </Link>
          ) : null}
          {savedCount ? (
            <Link href={href("/spremljeno")} className="site-nav__saved" onClick={close}>
              <span aria-hidden="true">♥</span> {t.saved} <span className="site-nav__count">{savedCount}</span>
            </Link>
          ) : null}
          <Link href={href("/cv")} className="site-nav__cta" onClick={close}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
              <path d="M14 3v5h5M9 13h6M9 17h4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            {t.smartSearch}
          </Link>
        </nav>

        <div className="site-nav__tools">
          <LanguageSwitcher />
          <button
            className={`site-nav__toggle ${open ? "site-nav__toggle--open" : ""}`}
            aria-label={open ? t.closeMenu : t.openMenu}
            aria-expanded={open}
            onClick={() => setOpen((o) => !o)}
          >
            <span />
            <span />
            <span />
          </button>
        </div>
      </div>
    </header>
  )
}
