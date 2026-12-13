import Link from "next/link"
import JobBrowser from "../../../components/job/JobBrowser"
import { getFilters, getJobs, JOBS_PER_PAGE } from "../../../lib/api"
import { salaryAmount } from "../../../lib/format"
import { LangProps, Locale, localePath } from "../../../lib/i18n"
import { pageMetadata } from "../../../lib/seo"
import { Job } from "../../../lib/types"

export const revalidate = 3600

const TOP_COUNT = 10

const META = {
  hr: {
    title: "Studentski poslovi sa satnicom",
    description:
      "Studentski poslovi svih student servisa u Hrvatskoj, s vidljivom satnicom. Pogledaj najbolje plaćene studentske poslove i filtriraj po gradu i vrsti posla.",
  },
  en: {
    title: "Student jobs in Croatia with the hourly pay",
    description:
      "Student jobs from every student service in Croatia, with the hourly pay listed. See the best-paid ones and filter by city and type of work.",
  },
}

const COPY = {
  hr: {
    topTitle: "Najbolje plaćeni studentski poslovi",
    topNote: "10 najviših satnica među trenutno otvorenim oglasima. Ažurira se svaki dan.",
    source: "Oglasi student servisa preuzeti s",
  },
  en: {
    topTitle: "Best-paid student jobs right now",
    topNote: "The 10 highest hourly rates among open ads. Updated daily.",
    source: "Student service ads via",
  },
}

export function generateMetadata({ params }: LangProps) {
  return pageMetadata({ locale: params.lang, ...META[params.lang], path: "/studentski-poslovi" })
}

const EMPTY = { jobs: [] as Job[], total: 0, page: 1, per_page: JOBS_PER_PAGE }

function TopPaid({ jobs, locale }: { jobs: Job[]; locale: Locale }) {
  const t = COPY[locale]
  if (!jobs.length) return null
  return (
    <section className="student-top" aria-labelledby="student-top-title">
      <h2 id="student-top-title">{t.topTitle}</h2>
      <p className="student-top__note">{t.topNote}</p>
      <ol className="student-top__list">
        {jobs.map((job) => (
          <li key={job.id}>
            <Link href={localePath(locale, `/jobs/${job.id}`)} className="student-top__item">
              <span className="student-top__pay">{salaryAmount(job, locale)}</span>
              <span className="student-top__title">{job.title}</span>
              <span className="student-top__meta">{[job.company, job.location].filter(Boolean).join(" · ")}</span>
            </Link>
          </li>
        ))}
      </ol>
      <p className="student-top__source">
        {t.source}{" "}
        <a href="https://studentposao.hr" target="_blank" rel="noopener">
          StudentPosao.hr
        </a>
      </p>
    </section>
  )
}

export default async function StudentJobsPage({ params }: LangProps) {
  const locale = params.lang
  const [jobsRes, topRes, filtersRes] = await Promise.all([
    getJobs({ page: 1, per_page: JOBS_PER_PAGE, salary_shown: "yes", sort: "newest", student: "yes" }, { revalidate: 3600 }).catch(
      () => EMPTY,
    ),
    getJobs({ page: 1, per_page: TOP_COUNT, salary_shown: "yes", sort: "salary_desc", student: "yes" }, { revalidate: 3600 }).catch(
      () => EMPTY,
    ),
    getFilters({ revalidate: 3600 }, "yes").catch(() => undefined),
  ])

  return (
    <main>
      <JobBrowser initialJobs={jobsRes.jobs} initialTotal={jobsRes.total} initialFilterData={filtersRes} student>
        <TopPaid jobs={topRes.jobs} locale={locale} />
      </JobBrowser>
    </main>
  )
}
