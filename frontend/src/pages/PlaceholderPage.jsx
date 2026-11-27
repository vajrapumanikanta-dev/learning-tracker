import { ArrowRight, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge, Button, Card, EmptyState, PageContainer } from '../components/ui.jsx'

function PlaceholderPage({ item }) {
  const Icon = item.icon

  return (
    <PageContainer className="placeholder-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Learning workspace</p>
          <h1>{item.label}</h1>
          <p className="page-heading__description">
            A dedicated space for your {item.label.toLowerCase()}.
          </p>
        </div>
        <Badge variant="blue">Foundation ready</Badge>
      </div>
      <Card className="placeholder-card">
        <EmptyState
          icon={Icon}
          title={`${item.label} is ready for your learning journey`}
          description="This area is part of your workspace foundation. Its learning tools will be added in a later stage."
          action={
            <Button as={Link} to="/" variant="secondary" icon={ArrowRight}>
              Back to dashboard
            </Button>
          }
        />
        <div className="placeholder-card__note">
          <Sparkles aria-hidden="true" size={16} />
          <span>Nothing to configure just yet — your workspace is set up.</span>
        </div>
      </Card>
    </PageContainer>
  )
}

export default PlaceholderPage
