
import type { DocumentData } from './types';

interface CompanyCustomerSectionProps {
  data: DocumentData;
}

export function CompanyCustomerSection({ data }: CompanyCustomerSectionProps) {
  const company = data.company;
  const customer = data.customer;

  return (
    <div className="grid grid-cols-2 gap-8 mt-2">
      {/* LEFT: Company Details */}
      <div className="flex flex-col text-sm text-gray-700">
        <h3 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">
          From
        </h3>
        
        {company?.name && (
          <div className="font-bold text-gray-900 text-base mb-1">{company.name}</div>
        )}
        
        {company?.address_line1 && <div>{company.address_line1}</div>}
        {company?.address_line2 && <div>{company.address_line2}</div>}
        
        {(company?.city || company?.state || company?.pincode) && (
          <div>
            {[company.city, company.state, company.pincode].filter(Boolean).join(', ')}
          </div>
        )}
        
        <div className="mt-2 flex flex-col gap-0.5">
          {company?.phone && (
            <div><span className="font-medium mr-1">Phone:</span>{company.phone}</div>
          )}
          {company?.email && (
            <div><span className="font-medium mr-1">Email:</span>{company.email}</div>
          )}
          {company?.website && (
            <div><span className="font-medium mr-1">Web:</span>{company.website}</div>
          )}
          {company?.gstin && (
            <div className="mt-1"><span className="font-medium mr-1">GSTIN:</span>{company.gstin}</div>
          )}
          {company?.pan && (
            <div><span className="font-medium mr-1">PAN:</span>{company.pan}</div>
          )}
        </div>
      </div>

      {/* RIGHT: Customer Details */}
      <div className="flex flex-col text-sm text-gray-700">
        <h3 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">
          Bill To
        </h3>
        
        {customer?.name && (
          <div className="font-bold text-gray-900 text-base mb-1">{customer.name}</div>
        )}
        
        {/* Billing Address */}
        <div className="mt-1">
          <div className="text-xs font-semibold text-gray-500 mb-0.5">Billing Address:</div>
          {customer?.billing_address_line1 ? (
            <>
              <div>{customer.billing_address_line1}</div>
              {customer?.billing_address_line2 && <div>{customer.billing_address_line2}</div>}
              {(customer?.billing_city || customer?.billing_state || customer?.billing_pincode) && (
                <div>
                  {[customer.billing_city, customer.billing_state, customer.billing_pincode].filter(Boolean).join(', ')}
                </div>
              )}
            </>
          ) : (
            <>
              {customer?.address && <div>{customer.address}</div>}
              {(customer?.city || customer?.state || customer?.pincode) && (
                <div>
                  {[customer.city, customer.state, customer.pincode].filter(Boolean).join(', ')}
                </div>
              )}
            </>
          )}
        </div>

        {/* Shipping Address */}
        {(customer?.shipping_address_line1 || customer?.shipping_city) && (
          <div className="mt-2">
            <div className="text-xs font-semibold text-gray-500 mb-0.5">Shipping Address:</div>
            <div>{customer.shipping_address_line1}</div>
            {customer?.shipping_address_line2 && <div>{customer.shipping_address_line2}</div>}
            {(customer?.shipping_city || customer?.shipping_state || customer?.shipping_pincode) && (
              <div>
                {[customer.shipping_city, customer.shipping_state, customer.shipping_pincode].filter(Boolean).join(', ')}
              </div>
            )}
          </div>
        )}
        
        <div className="mt-2 flex flex-col gap-0.5">
          {customer?.phone && (
            <div><span className="font-medium mr-1">Phone:</span>{customer.phone}</div>
          )}
          {customer?.email && (
            <div><span className="font-medium mr-1">Email:</span>{customer.email}</div>
          )}
          {customer?.website && (
            <div><span className="font-medium mr-1">Web:</span>{customer.website}</div>
          )}
          {customer?.gstin && (
            <div className="mt-1"><span className="font-medium mr-1">GSTIN:</span>{customer.gstin}</div>
          )}
        </div>
      </div>
    </div>
  );
}
